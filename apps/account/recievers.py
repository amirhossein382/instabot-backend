from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db import transaction
from django.dispatch import receiver

from apps.core.utils import Logger
from apps.core.tasks import resum_all_account_periodic_tasks, pause_all_account_periodic_tasks
from .models import InstagramAccount

_logger = Logger()

LOGIN_RECOVERABLE_PAUSE_REASONS = {
    "manual:user_logout",
    "manual:authentication_required",
    "manual:challenge_required",
    "manual:captcha_required",
}


@receiver(
    user_logged_in,
    dispatch_uid="instagram_resume_periodic_analysis",
)
def resume_periodic_analysis(sender, request, user, **kwargs):
    op = "resume_periodic_analysis"

    try:
        account = InstagramAccount.objects.get(user=user)

    except InstagramAccount.DoesNotExist:
        return

    # First login must initialize the profile first.
    if not account.is_initialized:
        return

    if not account.is_analyses_paused:
        return

    resumed = resum_all_account_periodic_tasks(
        account,
        allowed_manual_reasons=LOGIN_RECOVERABLE_PAUSE_REASONS,
    )

    if resumed:
        _logger.log_event(
            op,
            f"Account {account.pk} logged in. Periodic tasks resumed.",
        )
    else:
        _logger.log_event(
            op,
            (
                f"Account {account.pk} login succeeded, "
                f"but current pause policy does not allow automatic resume. "
                f"Reason: {account.periodic_tasks_pause_reason}"
            ),
            level="WARNING",
        )


@receiver(
    user_logged_out,
    dispatch_uid="instagram_pause_periodic_analysis",
)
def pause_periodic_analysis(sender, request, user, **kwargs):
    op = "pause_periodic_analysis"

    if user is None:
        return

    try:
        with transaction.atomic():

            account = (
                InstagramAccount.objects
                .select_for_update()
                .get(user=user)
            )

            if not account.is_initialized:
                return

            # Do not overwrite an existing restriction.
            # For example, a SessionExpired handler may already
            # have saved manual:authentication_required.
            if account.is_analyses_paused:
                return

            pause_all_account_periodic_tasks(account)

            account.refresh_from_db(
                fields=("is_analyses_paused",)
            )

            account.periodic_tasks_paused_until = None
            account.periodic_tasks_pause_reason = "manual:user_logout"

            account.save(
                update_fields=(
                    "periodic_tasks_paused_until",
                    "periodic_tasks_pause_reason",
                )
            )

        _logger.log_event(
            op,
            f"Account {account.pk} logged out. Periodic tasks paused.",
        )

    except InstagramAccount.DoesNotExist:
        return
