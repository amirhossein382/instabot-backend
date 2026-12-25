from celery import Task, shared_task
from celery.exceptions import Ignore
from django.db import transaction
from django.utils import timezone
from django.utils.timezone import timedelta

from apps.account.models import InstagramAccount
from apps.enums import NotificationsTypeEnum
from apps.proxy.services import ProxyService
from apps.account.services import AccountService
from apps.analytics.services import AnalyticsService
from apps.profiles.services import ProfileService
from apps.notifications import tasks as notifications_tasks
from apps.core.utils.logger import Logger
from apps.core.utils.instagram_client.exceptions.exceptions import (
    InstagramConnectionError, InstagramThrottled,
    InstagramTwoFactorRequired, InstagramUnauthorized, InstagramActionBlocked, InstagramProxyBlocked,
    InstagramChallengeRequired, InstagramCaptchaRequired, InstagramAccountSuspended, InstagramCredentialsMissing,
    InstagramLoginRejected, InstagramReauthenticationFailed, InstagramSessionExpired, InstagramError, InstagramIpBlocked
)

_logger = Logger()
_proxy_svc = ProxyService()
_account_svc = AccountService()
_profile_svc = ProfileService()
_analytics_svc = AnalyticsService()

# ==================================================================
# Retry and Cooldown Configuration
# ==================================================================

CONNECTION_RETRY_DELAY = 120
CONNECTION_MAX_RETRIES = 3

RATE_LIMIT_COOLDOWNS = {
    "http_429": 15 * 60,
    "please_wait": 30 * 60,
    "rate_limit_error": 60 * 60,
}

FEEDBACK_REQUIRED_COOLDOWN = 12 * 60 * 60

SESSION_EXPIRED_ERRORS = (
    InstagramSessionExpired,
    InstagramReauthenticationFailed,
    InstagramUnauthorized,
    InstagramLoginRejected,
    InstagramCredentialsMissing,
)


# ==================================================================
# Logging
# ==================================================================

def _log_periodic_error(
        operation: str,
        account,
        message: str,
        level: str = "ERROR",
):
    _logger.log_event(
        operation,
        f"[Account: {account.pk}] {message}",
        level=level,
    )


# ==================================================================
# Notification
# ==================================================================

def _notify_periodic_error(
        account,
        title: str,
        message: str,
):
    op = "_notify_periodic_error"
    try:
        notifications_tasks.create_notification(
            account_id=account.pk,
            profile=None,
            title=title,
            message=message,
            notif_type=NotificationsTypeEnum.ERROR,
        )

    except Exception:
        _log_periodic_error(op, account, "Failed to create Instagram notification.")


# ==================================================================
# Account Pause Management
# ==================================================================

def _pause_account_with_policy(
        account,
        *,
        reason: str,
        title: str,
        message: str,
        cooldown_seconds: int | None = None,
):
    """
    Pause all periodic analyses and persist the pause policy.

    cooldown_seconds=None:
        Manual recovery required.

    cooldown_seconds=int:
        Automatic recovery after the cooldown.
        A newer cooldown can extend an existing cooldown.
        It cannot override a manual pause.
    """

    # Disable the existing django-celery-beat account schedules.
    pause_all_account_periodic_tasks(account)

    resume_at = None

    with transaction.atomic():

        locked_account = (
            InstagramAccount.objects
            .select_for_update()
            .get(pk=account.pk)
        )

        current_reason = (
            locked_account.periodic_tasks_pause_reason
        )

        current_resume_at = (
            locked_account.periodic_tasks_paused_until
        )

        locked_account.is_analyses_paused = True

        if cooldown_seconds is None:

            # Manual pause takes precedence over timed cooldowns.
            locked_account.periodic_tasks_paused_until = None
            locked_account.periodic_tasks_pause_reason = (
                f"manual:{reason}"
            )

        elif current_reason.startswith("manual:"):

            # Do not override an existing manual restriction.
            pass

        else:

            proposed_resume_at = (
                    timezone.now()
                    + timedelta(seconds=cooldown_seconds)
            )

            if (
                    current_resume_at is None
                    or proposed_resume_at > current_resume_at
            ):
                resume_at = proposed_resume_at

                locked_account.periodic_tasks_paused_until = (
                    proposed_resume_at
                )

                locked_account.periodic_tasks_pause_reason = (
                    f"cooldown:{reason}"
                )

            else:
                # Preserve the longer existing cooldown.
                resume_at = current_resume_at

        locked_account.save(
            update_fields=(
                "is_analyses_paused",
                "periodic_tasks_paused_until",
                "periodic_tasks_pause_reason",
            )
        )

    # Schedule only after the database transaction is committed.
    if resume_at is not None:
        transaction.on_commit(
            lambda: apply_sync_resume_all_account_tasks.apply_async(
                args=(account.pk,),
                eta=resume_at,
            )
        )

    _notify_periodic_error(
        account,
        title=title,
        message=message,
    )


# ==================================================================
# Connection Error
# ==================================================================

def _handle_connection_error(
        task,
        operation: str,
        exception: InstagramConnectionError,
        account,
):
    retries = task.request.retries

    if retries < CONNECTION_MAX_RETRIES:
        _log_periodic_error(
            operation,
            account,
            (
                f"Instagram connection error. "
                f"Retry {retries + 1}/{CONNECTION_MAX_RETRIES} "
                f"in {CONNECTION_RETRY_DELAY} seconds."
            ),
            level="WARNING",
        )

        raise task.retry(
            exc=exception,
            countdown=CONNECTION_RETRY_DELAY,
            max_retries=CONNECTION_MAX_RETRIES,
        )

    _log_periodic_error(
        operation,
        account,
        (
            "Maximum connection retries exceeded. "
            "The current operation failed."
        ),
    )

    _notify_periodic_error(
        account,
        title="Connection Error",
        message=(
            "Could not connect to Instagram after several attempts. "
            "The next scheduled analysis will try again."
        ),
    )

    # Important:
    # Do not rotate internal_proxy because the current Client
    # does not use it.
    # Do not pause the entire account for an ordinary connection error.
    raise exception


# ==================================================================
# Rate Limit
# ==================================================================

def _handle_throttled(
        operation: str,
        exception: InstagramThrottled,
        account,
):
    default_cooldown = RATE_LIMIT_COOLDOWNS.get(
        exception.reason,
        60 * 60,
    )

    provider_retry_after = exception.retry_after_seconds

    if (
            isinstance(provider_retry_after, int)
            and not isinstance(provider_retry_after, bool)
            and provider_retry_after > 0
    ):
        cooldown = max(
            default_cooldown,
            provider_retry_after,
        )
    else:
        cooldown = default_cooldown

    _log_periodic_error(
        operation,
        account,
        (
            f"Instagram rate limit. "
            f"Reason: {exception.reason}. "
            f"Cooldown: {cooldown // 60} minutes."
        ),
        level="WARNING",
    )

    _pause_account_with_policy(
        account,
        reason="rate_limit",
        title="Instagram Rate Limit",
        message=(
            "Instagram has temporarily limited account activity. "
            f"Analyses will resume after approximately "
            f"{cooldown // 60} minutes."
        ),
        cooldown_seconds=cooldown,
    )


# ==================================================================
# Feedback Required
# ==================================================================

def _handle_action_blocked(
        operation: str,
        exception: InstagramActionBlocked,
        account,
):
    _log_periodic_error(
        operation,
        account,
        "Instagram returned FeedbackRequired.",
        level="ERROR",
    )

    _pause_account_with_policy(
        account,
        reason="feedback_required",
        title="Feedback Required",
        message=(
            "Instagram has temporarily restricted account activity. "
            "Analyses have been paused for 12 hours."
        ),
        cooldown_seconds=FEEDBACK_REQUIRED_COOLDOWN,
    )


# ==================================================================
# Challenge / Two Factor
# ==================================================================

def _handle_challenge_required(
        operation: str,
        exception: InstagramError,
        account,
):
    if isinstance(exception, InstagramTwoFactorRequired):
        reason = "challenge_required"
        title = "Two-Factor Verification"
        message = (
            "Instagram requires two-factor verification. "
            "Please complete the verification and login again."
        )

    elif isinstance(exception, InstagramCaptchaRequired):
        reason = "captcha_required"
        title = "CAPTCHA Verification"
        message = (
            "Instagram requires CAPTCHA verification. "
            "Please complete it using the official Instagram app."
        )

    else:
        reason = "challenge_required"
        title = "Instagram Challenge"
        message = (
            "Instagram requires additional account verification. "
            "Please resolve the challenge using the official Instagram app."
        )

    _log_periodic_error(
        operation,
        account,
        (
            f"{type(exception).__name__}. "
            "Manual verification required."
        ),
    )

    _pause_account_with_policy(
        account,
        reason=reason,
        title=title,
        message=message,
    )


# ==================================================================
# Authentication
# ==================================================================

def _handle_session_expired(
        operation: str,
        exception: InstagramError,
        account,
):
    _log_periodic_error(
        operation,
        account,
        (
            f"Instagram authentication lost: "
            f"{type(exception).__name__}. "
            "Django logout required."
        ),
    )

    # First, stop all account analyses.
    _pause_account_with_policy(
        account,
        reason="authentication_required",
        title="Authentication Required",
        message=(
            "Your Instagram session has expired. "
            "Please login to your Instagram account again."
        ),
    )

    # Then invalidate Django authentication through your existing service.
    try:
        _account_svc.logout_django_by_user(account.user)

    except Exception:
        _log_periodic_error(operation, account, "Django logout failed after Instagram session expiration. ")


# ==================================================================
# Account Suspended
# ==================================================================

def _handle_account_suspended(
        operation: str,
        exception: InstagramAccountSuspended,
        account,
):
    _log_periodic_error(
        operation,
        account,
        "Instagram account is suspended.",
    )

    _pause_account_with_policy(
        account,
        reason="account_suspended",
        title="Instagram Account Suspended",
        message=(
            "Instagram has suspended this account. "
            "Please review its status using the official Instagram app."
        ),
    )


# ==================================================================
# Proxy / IP Block
# ==================================================================

def _handle_network_block(
        operation: str,
        exception: InstagramError,
        account,
):
    if isinstance(exception, InstagramIpBlocked):
        reason = "ip_blocked"
        title = "Network IP Blocked"

        message = (
            "Instagram has blocked the outgoing IP address. "
            "Please check your internet connection or network."
        )

    else:
        reason = "proxy_blocked"
        title = "Proxy Blocked"

        message = (
            "Instagram reported a blocked proxy address. "
            "Proxy rotation is currently disabled in the application. "
            "Please check the configured network."
        )

    _log_periodic_error(
        operation,
        account,
        (
            f"{type(exception).__name__}. "
            "Automatic proxy rotation skipped because proxy is disabled."
        ),
    )

    _pause_account_with_policy(
        account,
        reason=reason,
        title=title,
        message=message,
    )


# ==================================================================
# Main Periodic Exception Handler
# ==================================================================

def instagram_periodic_exception_handler(
        task,
        operation: str,
        exception: Exception,
        account,
):
    """
    Central exception handler for Instagram account analysis tasks.

    Handles only the four selected periodic/analysis Celery tasks.
    """

    # --------------------------------------------------------------
    # Connection
    # --------------------------------------------------------------

    if isinstance(exception, InstagramConnectionError):
        return _handle_connection_error(
            task,
            operation,
            exception,
            account,
        )

    # --------------------------------------------------------------
    # Rate limit
    # --------------------------------------------------------------

    if isinstance(exception, InstagramThrottled):
        return _handle_throttled(
            operation,
            exception,
            account,
        )

    # --------------------------------------------------------------
    # Feedback Required
    # --------------------------------------------------------------

    if isinstance(exception, InstagramActionBlocked):
        return _handle_action_blocked(
            operation,
            exception,
            account,
        )

    # --------------------------------------------------------------
    # Session expiration and authentication
    # --------------------------------------------------------------

    if isinstance(exception, SESSION_EXPIRED_ERRORS):
        return _handle_session_expired(
            operation,
            exception,
            account,
        )

    # --------------------------------------------------------------
    # Two Factor and Challenge
    # --------------------------------------------------------------

    if isinstance(
            exception,
            (
                    InstagramTwoFactorRequired,
                    InstagramChallengeRequired,
                    InstagramCaptchaRequired,
            ),
    ):
        return _handle_challenge_required(
            operation,
            exception,
            account,
        )

    # --------------------------------------------------------------
    # Account suspension
    # --------------------------------------------------------------

    if isinstance(exception, InstagramAccountSuspended):
        return _handle_account_suspended(
            operation,
            exception,
            account,
        )

    # --------------------------------------------------------------
    # Proxy and IP block
    # --------------------------------------------------------------

    if isinstance(
            exception,
            (
                    InstagramProxyBlocked,
                    InstagramIpBlocked,
            ),
    ):
        return _handle_network_block(
            operation,
            exception,
            account,
        )

    # --------------------------------------------------------------
    # Other Instabot Instagram exceptions
    # --------------------------------------------------------------

    if isinstance(exception, InstagramError):
        level = (
            "WARNING"
            if exception.status_code < 500
            else "ERROR"
        )

        _log_periodic_error(
            operation,
            account,
            (
                f"Instagram operation failed: "
                f"{type(exception).__name__} "
                f"({exception.code})."
            ),
            level=level,
        )

        # Do not pause or logout the account for operation-level errors.
        raise exception

    # --------------------------------------------------------------
    # Unexpected Python / Django / Database exceptions
    # --------------------------------------------------------------
    _log_periodic_error(operation, account, "Unhandled periodic task exception.")

    raise exception


class BaseRetryTask(Task):
    autoretry_for = (ConnectionError, TimeoutError)
    retry_kwargs = {"max_retries": 3}
    retry_backoff = True


class AuthenticatedAccountTask(BaseRetryTask):
    abstract = True

    def before_start(
            self,
            task_id,
            args,
            kwargs,
    ):
        account_id = (
                kwargs.get("account_id")
                or (args[0] if args else None)
        )

        if account_id is None:
            raise ValueError(
                "Instagram account ID is required."
            )

        account = InstagramAccount.objects.only(
            "id",
            "is_analyses_paused",
        ).get(pk=account_id)

        if account.is_analyses_paused:
            raise Ignore()


def pause_all_account_periodic_tasks(
        account: InstagramAccount,
):
    op = "pause_all_account_periodic_tasks"

    _logger.log_event(
        op,
        f"Pausing all periodic tasks for account {account.pk}.",
    )
    _profile_svc.config.pause_or_resume_update_profile_info_periodic_task(
        account.pk,
        pause=True,
    )
    _analytics_svc.config.pause_or_resume_daily_growth_logs_periodic_task(
        account.pk,
        pause=True,
    )
    account.is_analyses_paused = True
    account.save(
        update_fields=("is_analyses_paused",)
    )
    _logger.log_event(
        op,
        f"All periodic tasks paused for account {account.pk}.",
    )


def _resume_account_tasks_locked(
        account: InstagramAccount,
):
    """
    Internal function.
    The account row must already be locked by select_for_update().
    """

    _profile_svc.config.pause_or_resume_update_profile_info_periodic_task(
        account.pk,
        pause=False,
    )

    _analytics_svc.config.pause_or_resume_daily_growth_logs_periodic_task(
        account.pk,
        pause=False,
    )

    account.is_analyses_paused = False
    account.periodic_tasks_paused_until = None
    account.periodic_tasks_pause_reason = ""

    account.save(
        update_fields=(
            "is_analyses_paused",
            "periodic_tasks_paused_until",
            "periodic_tasks_pause_reason",
        )
    )


def resum_all_account_periodic_tasks(
        account: InstagramAccount,
        *,
        allowed_manual_reasons: set[str] | None = None,
) -> bool:
    allowed_manual_reasons = allowed_manual_reasons or set()

    with transaction.atomic():

        locked_account = (
            InstagramAccount.objects
            .select_for_update()
            .get(pk=account.pk)
        )

        if not locked_account.is_analyses_paused:
            return False

        reason = locked_account.periodic_tasks_pause_reason
        resume_at = locked_account.periodic_tasks_paused_until

        if reason.startswith("manual:"):

            if reason not in allowed_manual_reasons:
                return False

        elif reason.startswith("cooldown:"):

            if resume_at is None or timezone.now() < resume_at:
                return False

        else:
            # Unknown or legacy pause state.
            return False

        _resume_account_tasks_locked(locked_account)

    return True


@shared_task
def apply_sync_resume_all_account_tasks(account_id):
    op = "apply_sync_resume_all_account_tasks"

    resume_at = None
    resumed = False

    with transaction.atomic():

        account = (
            InstagramAccount.objects
            .select_for_update()
            .get(pk=account_id)
        )

        if not account.is_analyses_paused:
            return

        pause_reason = account.periodic_tasks_pause_reason
        resume_at = account.periodic_tasks_paused_until

        # Only timed cooldowns can be automatically resumed.
        if not pause_reason.startswith("cooldown:"):
            return

        if resume_at is None:
            return

        if timezone.now() < resume_at:
            pass

        else:
            _resume_account_tasks_locked(account)
            resumed = True

    if not resumed:
        apply_sync_resume_all_account_tasks.apply_async(
            args=(account_id,),
            eta=resume_at,
        )
        return

    _logger.log_event(
        op,
        f"Account {account_id} resumed successfully.",
    )

