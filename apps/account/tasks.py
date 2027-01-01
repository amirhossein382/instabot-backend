from celery import shared_task
from django.db import transaction
from django.utils.timezone import now
from apps.core.utils import Logger
from apps.core.utils.instagram_client import get_instagram_account_client
from apps.profiles.services import ProfileService
from apps.profiles.signals import profile_initialized
from .models import InstagramAccount

_profile_svc = ProfileService()
_logger = Logger()


@shared_task
def initialize_instagram_account(account_id):
    with transaction.atomic():
        account = InstagramAccount.objects.select_for_update().get(
            pk=account_id
        )

        if account.is_initialized:
            return

        if account.initialization_status != (
                InstagramAccount.InitializationStatus.PENDING
        ):
            return

        account.initialization_status = (
            InstagramAccount.InitializationStatus.RUNNING
        )
        account.initialization_started_at = now()
        account.initialization_error = ""

        account.save(update_fields=(
            "initialization_status",
            "initialization_started_at",
            "initialization_error",
        ))

    try:
        client = get_instagram_account_client(account.client_settings)

        _profile_svc.fetch_profile_info(account, client)
        _profile_svc.fetch_medias(account, client)
        _profile_svc.fetch_followers(account, client)
        _profile_svc.fetch_followings(account, client)

        _profile_svc.analyze_follower_changes(account=account)

        with transaction.atomic():
            account = InstagramAccount.objects.select_for_update().get(
                pk=account_id
            )

            account.is_initialized = True
            account.initialization_status = (
                InstagramAccount.InitializationStatus.COMPLETED
            )
            account.initialization_started_at = None
            account.initialization_error = ""
            account.last_followers_check = now()
            account.last_media_check = now()

            account.save(update_fields=(
                "is_initialized",
                "initialization_status",
                "initialization_started_at",
                "initialization_error",
                "last_followers_check",
                "last_media_check",
            ))

            transaction.on_commit(
                lambda: profile_initialized.send(
                    sender=InstagramAccount,
                    account_id=account.pk,
                ),
                robust=True,
            )

    except Exception as exc:
        InstagramAccount.objects.filter(
            pk=account_id,
            is_initialized=False,
            initialization_status=InstagramAccount.InitializationStatus.RUNNING,
        ).update(
            initialization_status=InstagramAccount.InitializationStatus.FAILED,
            initialization_started_at=None,
            initialization_error="Initialization failed. Please try again.",
        )

        _logger.log_event(
            "initialize_instagram_account",
            f"Initialization failed for account {account_id}: {type(exc).__name__}",
            level="ERROR",
        )
        raise
