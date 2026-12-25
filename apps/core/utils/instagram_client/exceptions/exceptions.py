from typing import ClassVar

from .instagrapi_exceptions import *


# ==================================================================
# Base Exception/
# ==================================================================

class InstagramError(Exception):
    """
    Base exception for all Instagram-related errors in Instabot.
    """

    status_code: ClassVar[int] = 502
    code: ClassVar[str] = "instagram_error"
    default_message: ClassVar[str] = "An Instagram service error occurred."

    def __init__(
            self,
            detail: str | None = None,
            *,
            provider_exception: str | None = None,
            provider_status_code: int | None = None,
            provider_error_type: str | None = None,
    ):
        self.detail = detail or self.default_message

        # Safe diagnostic metadata. Never expose these fields directly
        # through public API responses.
        self.provider_exception = provider_exception
        self.provider_status_code = provider_status_code
        self.provider_error_type = provider_error_type

        super().__init__(self.detail)

    def __str__(self) -> str:
        return self.detail


# ==================================================================
# Authentication Exceptions
# ==================================================================

class InstagramAuthenticationError(InstagramError):
    code = "instagram_authentication_error"
    default_message = "Instagram authentication failed."


class InstagramLoginRejected(InstagramAuthenticationError):
    status_code = 401
    code = "instagram_login_rejected"
    default_message = (
        "Instagram rejected the login attempt. "
        "Check your credentials and account login status."
    )


class InstagramCredentialsMissing(InstagramAuthenticationError):
    status_code = 400
    code = "instagram_credentials_missing"
    default_message = "Instagram login credentials are missing."


class InstagramTwoFactorRequired(InstagramAuthenticationError):
    status_code = 428
    code = "instagram_two_factor_required"
    default_message = "Two-factor verification is required."


class InstagramChallengeRequired(InstagramAuthenticationError):
    status_code = 428
    code = "instagram_challenge_required"
    default_message = "Instagram requires additional account verification."


class InstagramCaptchaRequired(InstagramAuthenticationError):
    status_code = 428
    code = "instagram_captcha_required"
    default_message = "Instagram requires CAPTCHA verification."


class InstagramSessionExpired(InstagramAuthenticationError):
    status_code = 401
    code = "instagram_session_expired"
    default_message = "Instagram session has expired. Please login again."


class InstagramReauthenticationFailed(InstagramAuthenticationError):
    status_code = 401
    code = "instagram_reauthentication_failed"
    default_message = "Instagram session recovery failed. Please login again."


class InstagramUnauthorized(InstagramAuthenticationError):
    status_code = 401
    code = "instagram_unauthorized"
    default_message = "Instagram authorization failed."


class InstagramAccountSuspended(InstagramAuthenticationError):
    status_code = 403
    code = "instagram_account_suspended"
    default_message = "Instagram account has been suspended."


# ==================================================================
# Rate Limit and Account Restrictions
# ==================================================================

class InstagramThrottled(InstagramError):
    """
    Instagram rate limiting.

    reason:
        http_429
        please_wait
        rate_limit_error
    """

    status_code = 429
    code = "instagram_throttled"
    default_message = "Instagram rate limit reached. Please try again later."

    def __init__(
            self,
            detail: str | None = None,
            *,
            reason: str | None = None,
            retry_after_seconds: int | None = None,
            **metadata,
    ):
        self.reason = reason
        self.retry_after_seconds = retry_after_seconds

        super().__init__(detail, **metadata)


class InstagramActionBlocked(InstagramError):
    status_code = 423
    code = "instagram_action_blocked"
    default_message = (
        "Instagram temporarily restricted this account's activity."
    )


# ==================================================================
# Proxy and Network Exceptions
# ==================================================================

class InstagramConnectionError(InstagramError):
    status_code = 503
    code = "instagram_connection_error"
    default_message = "Could not establish a connection with Instagram."


class InstagramProxyBlocked(InstagramError):
    status_code = 503
    code = "instagram_proxy_blocked"
    default_message = "Instagram has blocked the current proxy IP."


class InstagramIpBlocked(InstagramError):
    status_code = 503
    code = "instagram_ip_blocked"
    default_message = (
        "Instagram has blocked the outgoing IP address."
    )


# ==================================================================
# Client and API Compatibility
# ==================================================================

class InstagramClientUpgradeRequired(InstagramError):
    status_code = 503
    code = "instagram_client_upgrade_required"
    default_message = "Instagram requires a newer client version."


class InstagramResponseDecodeError(InstagramError):
    status_code = 502
    code = "instagram_response_decode_error"
    default_message = "Instagram returned an invalid response."


class InstagramUpstreamRequestError(InstagramError):
    status_code = 502
    code = "instagram_upstream_request_error"
    default_message = "Instagram rejected an internal API request."


class InstagramUpstreamForbidden(InstagramError):
    status_code = 502
    code = "instagram_upstream_forbidden"
    default_message = "Instagram refused the requested operation."


class InstagramUpstreamResourceNotFound(InstagramError):
    status_code = 502
    code = "instagram_upstream_resource_not_found"
    default_message = "The requested Instagram API resource was not found."


class InstagramPaginationError(InstagramError):
    status_code = 502
    code = "instagram_pagination_error"
    default_message = "Instagram pagination failed."


# ==================================================================
# Media and Story Exceptions
# ==================================================================

class InstagramMediaError(InstagramError):
    code = "instagram_media_error"
    default_message = "Failed to resolve Instagram media."


class InstagramMediaNotFound(InstagramMediaError):
    status_code = 404
    code = "instagram_media_not_found"
    default_message = "Instagram media not found or no longer available."


class InstagramStoryNotFound(InstagramMediaError):
    status_code = 404
    code = "instagram_story_not_found"
    default_message = "Instagram story not found or no longer available."


class InstagramMediaUnavailable(InstagramMediaError):
    status_code = 404
    code = "instagram_media_unavailable"
    default_message = "This Instagram media is currently unavailable."


class InstagramInvalidMediaReference(InstagramMediaError):
    status_code = 400
    code = "instagram_invalid_media_reference"
    default_message = "Invalid Instagram media reference."


class InstagramPrivateAccount(InstagramMediaError):
    status_code = 403
    code = "instagram_private_account"
    default_message = "This Instagram account is private."


class InstagramUnknownMediaUrlType(InstagramMediaError):
    status_code = 400
    code = "instagram_unknown_media_url_type"
    default_message = "Invalid or unsupported Instagram media URL."


# ==================================================================
# User and Account Lookup Exceptions
# ==================================================================

class InstagramUserNotFound(InstagramError):
    status_code = 404
    code = "instagram_user_not_found"
    default_message = "Instagram user not found."


class InstagramAccountNotFound(InstagramError):
    status_code = 404
    code = "instagram_account_not_found"
    default_message = "Instagram account not found."


class InstagramInvalidTargetUser(InstagramError):
    status_code = 400
    code = "instagram_invalid_target_user"
    default_message = "Invalid Instagram user reference."


# ==================================================================
# Unknown Exceptions
# ==================================================================

class InstagramUnknownError(InstagramError):
    status_code = 502
    code = "instagram_unknown_error"
    default_message = "An unexpected error occurred while communicating with Instagram."


def _get_provider_metadata(exception: ClientError) -> dict:
    """
    Extract safe diagnostic metadata from Instagrapi exception.

    Never extract cookies, authorization headers, passwords,
    session settings or complete response payloads.
    """

    provider_status_code = getattr(exception, "code", None)

    if not isinstance(provider_status_code, int):
        provider_status_code = None

    provider_error_type = getattr(exception, "error_type", None)

    if not isinstance(provider_error_type, str):
        provider_error_type = None

    return {
        "provider_exception": type(exception).__name__,
        "provider_status_code": provider_status_code,
        "provider_error_type": provider_error_type,
    }


def _map(
        exception: ClientError,
        target: type[InstagramError],
        **kwargs,
) -> InstagramError:
    """
    Create a new Instabot exception while preserving safe
    diagnostic metadata from Instagrapi.
    """

    return target(
        **_get_provider_metadata(exception),
        **kwargs,
    )


def map_instagram_exception(
        exception: Exception,
) -> InstagramError | None:
    """
    Map Instagrapi exceptions to Instabot domain exceptions.

    Returns:
        InstagramError: If the exception belongs to Instagrapi.
        None: If the exception should not be handled by this mapper.

    Important:
        This function does not raise, retry, rotate proxies,
        modify accounts or perform any database operations.
    """

    # --------------------------------------------------------------
    # Already mapped
    # --------------------------------------------------------------

    if isinstance(exception, InstagramError):
        return exception

    # Only map Instagrapi ClientError exceptions.
    # Python, Django, Database and unrelated transport exceptions
    # must remain untouched.
    if not isinstance(exception, ClientError):
        return None

    # --------------------------------------------------------------
    # Client compatibility
    # Must be checked before the generic UnknownError fallback.
    # --------------------------------------------------------------

    if isinstance(exception, ClientNeedsUpgradeError):
        return _map(
            exception,
            InstagramClientUpgradeRequired,
        )

    # --------------------------------------------------------------
    # Two-factor and Challenge
    # --------------------------------------------------------------

    if isinstance(exception, TwoFactorRequired):
        return _map(
            exception,
            InstagramTwoFactorRequired,
        )

    if isinstance(exception, CaptchaChallengeRequired):
        return _map(
            exception,
            InstagramCaptchaRequired,
        )

    if isinstance(exception, ChallengeError):
        return _map(
            exception,
            InstagramChallengeRequired,
        )

    # --------------------------------------------------------------
    # Login and Session
    # --------------------------------------------------------------

    if isinstance(exception, BadPassword):
        return _map(
            exception,
            InstagramLoginRejected,
        )

    if isinstance(exception, BadCredentials):
        return _map(
            exception,
            InstagramCredentialsMissing,
        )

    if isinstance(exception, ReloginAttemptExceeded):
        return _map(
            exception,
            InstagramReauthenticationFailed,
        )

    if isinstance(exception, (LoginRequired, ClientLoginRequired)):
        return _map(
            exception,
            InstagramSessionExpired,
        )

    if isinstance(exception, ClientUnauthorizedError):
        return _map(
            exception,
            InstagramUnauthorized,
        )

    # --------------------------------------------------------------
    # Account restrictions
    # --------------------------------------------------------------

    if isinstance(exception, AccountSuspended):
        return _map(
            exception,
            InstagramAccountSuspended,
        )

    if isinstance(exception, FeedbackRequired):
        return _map(
            exception,
            InstagramActionBlocked,
        )

    # --------------------------------------------------------------
    # Rate limits
    # --------------------------------------------------------------

    if isinstance(exception, ClientThrottledError):
        return _map(
            exception,
            InstagramThrottled,
            reason="http_429",
        )

    if isinstance(exception, PleaseWaitFewMinutes):
        return _map(
            exception,
            InstagramThrottled,
            reason="please_wait",
        )

    if isinstance(exception, RateLimitError):
        return _map(
            exception,
            InstagramThrottled,
            reason="rate_limit_error",
        )

    # --------------------------------------------------------------
    # Proxy
    # --------------------------------------------------------------

    if isinstance(exception, ProxyAddressIsBlocked):
        return _map(
            exception,
            InstagramProxyBlocked,
        )

    if isinstance(exception, SentryBlock):
        return _map(
            exception,
            InstagramIpBlocked,
        )

    # --------------------------------------------------------------
    # Network and connection
    # --------------------------------------------------------------

    if isinstance(
            exception,
            (
                    GenericRequestError,
                    ClientConnectionError,
                    ClientRequestTimeout,
                    ClientIncompleteReadError,
            ),
    ):
        return _map(
            exception,
            InstagramConnectionError,
        )

    # --------------------------------------------------------------
    # Response parsing
    # --------------------------------------------------------------

    if isinstance(exception, ClientJSONDecodeError):
        return _map(
            exception,
            InstagramResponseDecodeError,
        )

    # --------------------------------------------------------------
    # Media and Story
    # --------------------------------------------------------------

    if isinstance(exception, StoryNotFound):
        return _map(
            exception,
            InstagramStoryNotFound,
        )

    if isinstance(exception, MediaNotFound):
        return _map(
            exception,
            InstagramMediaNotFound,
        )

    if isinstance(exception, MediaUnavailable):
        return _map(
            exception,
            InstagramMediaUnavailable,
        )

    if isinstance(exception, InvalidMediaId):
        return _map(
            exception,
            InstagramInvalidMediaReference,
        )

    # --------------------------------------------------------------
    # User and account lookup
    # --------------------------------------------------------------

    if isinstance(exception, UserNotFound):
        return _map(
            exception,
            InstagramUserNotFound,
        )

    if isinstance(exception, PrivateAccount):
        return _map(
            exception,
            InstagramPrivateAccount,
        )

    if isinstance(exception, InvalidTargetUser):
        return _map(
            exception,
            InstagramInvalidTargetUser,
        )

    # --------------------------------------------------------------
    # Pagination
    # --------------------------------------------------------------

    if isinstance(exception, WrongCursorError):
        return _map(
            exception,
            InstagramPaginationError,
        )

    # --------------------------------------------------------------
    # Other upstream HTTP errors
    # --------------------------------------------------------------

    if isinstance(exception, ClientForbiddenError):
        return _map(
            exception,
            InstagramUpstreamForbidden,
        )

    if isinstance(exception, ClientNotFoundError):
        return _map(
            exception,
            InstagramUpstreamResourceNotFound,
        )

    if isinstance(exception, (ClientBadRequestError,)):
        return _map(
            exception,
            InstagramUpstreamRequestError,
        )

    # --------------------------------------------------------------
    # Unknown Instagrapi ClientError
    # --------------------------------------------------------------

    return _map(
        exception,
        InstagramUnknownError,
    )
