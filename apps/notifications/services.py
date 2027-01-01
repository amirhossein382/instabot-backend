import threading

from firebase_admin import messaging, initialize_app, get_app, credentials
from django.conf import settings
from django.utils import timezone

from .models import PushNotifDevice, Notification
from apps.core.utils import Logger

_firebase_init_lock = threading.Lock()
logger = Logger()


class NotificationService:
    def __init__(self):
        self.Op = self.__class__.__name__

    @staticmethod
    def _initialize_push_service():
        try:
            return get_app()
        except ValueError:
            pass

        with _firebase_init_lock:
            try:
                return get_app()
            except ValueError:
                cred = credentials.Certificate(
                    settings.FIREBASE_CRED_PATH
                )
                return initialize_app(cred)

    def _ensure_push_service(self):
        return self._initialize_push_service()

    @classmethod
    def create_notification(cls, account, profile, title, message, notif_type):
        return Notification.objects.create(
            account=account, profile=profile, title=title,
            message=message, type=notif_type,
        )

    def send_push_notif_to_account(self, account, title, body, image=None):
        op = f"{self.Op}.send_push_notif_to_account"

        devices = PushNotifDevice.objects.filter(
            account=account,
            is_active=True,
        )

        if not devices.exists():
            logger.log_event(
                op,
                log_data=f"No active push devices found for account {account.pk}.",
                level="WARNING",
            )
            return []

        # Firebase initialization must fail visibly.
        try:
            firebase_app = self._ensure_push_service()
        except Exception as err:
            logger.log_event(
                op,
                log_data=(
                    f"Firebase initialization failed for account "
                    f"{account.pk}: {type(err).__name__}: {err}"
                ),
                level="ERROR",
            )
            raise

        successful_responses = []

        for device in devices.iterator():
            message = messaging.Message(
                notification=messaging.Notification(
                    title=title,
                    body=body,
                    image=image,
                ),
                token=device.token,
            )

            try:
                response = messaging.send(message, app=firebase_app)
                device.last_notified_at = timezone.now()
                device.save(update_fields=("last_notified_at",))
                successful_responses.append(response)
                logger.log_event(
                    op,
                    log_data=(
                        f"Notification sent successfully "
                        f"to device {device.pk}."
                    ),
                )

            except Exception as err:
                logger.log_event(
                    op,
                    log_data=(
                        f"Failed to send notification to device "
                        f"{device.pk}: {type(err).__name__}: {err}"
                    ),
                    level="ERROR",
                )

        return successful_responses
