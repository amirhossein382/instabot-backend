from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django_celery_beat.models import PeriodicTask

from apps.profiles.admin import ProfileAdmin
from apps.core.paginator import CustomModelAdminPaginator
from .forms import CustomUserChangeForm, CustomAdminUserCreationForm
from .models import InstagramAccount, SuperUser, AdminUser
from ..core.utils import Logger
from ..analytics.services import AnalyticsService
from ..profiles.services import ProfileService

User = get_user_model()

_logger = Logger()
_profile_svc = ProfileService()
_analytics_svc = AnalyticsService()


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    model = User
    paginator = CustomModelAdminPaginator
    form = CustomUserChangeForm
    add_form = CustomAdminUserCreationForm
    list_display = ("username", "email", "is_superuser")

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (_("Personal info"), {"fields": ("email",)}),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + ((None, {"fields": ["email"]}),)


@admin.register(AdminUser)
class AdminUserAdmin(CustomUserAdmin):
    list_display = ("username", "email", "is_active")
    list_filter = ("is_active",)


@admin.register(SuperUser)
class SuperUserAdmin(CustomUserAdmin):
    list_display = ("username", "email", "is_active")
    list_filter = ("is_active",)


@admin.register(InstagramAccount)
class InstagramAccountAdmin(admin.ModelAdmin):
    paginator = CustomModelAdminPaginator
    show_full_result_count = True
    search_fields = ("username",)
    exclude = ("client_settings",)
    list_display = ("username", "is_initialized", "is_analyses_paused")
    list_filter = ("is_initialized", "is_analyses_paused")
    readonly_fields = ("user",)
    inlines = (ProfileAdmin,)

    def username(self, obj):
        return obj.user.username

    def get_queryset(self, request):
        default_qs = super().get_queryset(request)
        return default_qs.select_related("user")

    def save_model(self, request, obj, form, change):
        op = "InstagramAccountAdmin.save_model"
        analyses_changed = "is_analyses_paused" in form.changed_data
        if analyses_changed:
            is_paused = obj.is_analyses_paused
            task_name = _profile_svc.config.update_profile_task_name.format(account_id=obj.pk)
            update_profile_task = PeriodicTask.objects.get(name=task_name)
            task_name = _analytics_svc.config.daily_growth_data_task_name.format(account_id=obj.pk)
            daily_growth_data_task = PeriodicTask.objects.get(name=task_name)
            if is_paused and (update_profile_task.enabled and daily_growth_data_task.enabled):
                _logger.log_event(op, "Analyses paused. disabling periodic tasks...")
                update_profile_task.enabled = False
                daily_growth_data_task.enabled = False
                _logger.log_event(op, "Disabled.")
            else:
                _logger.log_event(op, "Analyses resumed. resuming periodic tasks...")
                update_profile_task.enabled = True
                daily_growth_data_task.enabled = True
                _logger.log_event(op, "Resumed.")
            update_profile_task.save(update_fields=("enabled",))
            daily_growth_data_task.save(update_fields=("enabled",))

        super().save_model(request, obj, form, change)
        if analyses_changed:
            from django.contrib import messages
            messages.success(request, f"Analyses status synced with periodic task status.")
