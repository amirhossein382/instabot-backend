from requests.exceptions import ConnectionError, ProxyError, HTTPError
from instagrapi.exceptions import (
    BadPassword, PleaseWaitFewMinutes, LoginRequired, MediaNotFound, MediaUnavailable,
    ClientUnauthorizedError, ChallengeError, ClientUnauthorizedError, UnknownError, ClientRequestTimeout,
    FeedbackRequired, ClientConnectionError, GenericRequestError, ClientConnectionError, ClientIncompleteReadError,
    StoryNotFound, InvalidMediaId, UserNotFound, ClientError, ProxyAddressIsBlocked,
    SentryBlock, ClientThrottledError, RateLimitError, AccountSuspended, ReloginAttemptExceeded,
    ClientLoginRequired, CaptchaChallengeRequired, TwoFactorRequired,
    BadCredentials, ClientNeedsUpgradeError, ClientJSONDecodeError, PrivateAccount,
    InvalidTargetUser, WrongCursorError, ClientBadRequestError, ClientNotFoundError, ClientForbiddenError
)
