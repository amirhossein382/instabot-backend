import firebase_admin
from firebase_admin import messaging, initialize_app
from firebase_admin import credentials
from django.conf import settings
from django.utils import timezone

from .models import PushNotifDevice, Notification
from apps.core.utils import Logger

logger = Logger()


class NotificationService:
    def __init__(self):
        self.Op = self.__class__.__name__

        if not len(firebase_admin._apps):
            self._initialize_push_service()

    @staticmethod
    def _initialize_push_service():
        cred = credentials.Certificate(settings.FIREBASE_CRED_PATH)
        initialize_app(cred)

    @classmethod
    def create_notification(cls, account, profile, title, message, notif_type):
        return Notification.objects.create(
            account=account, profile=profile, title=title, message=message, type=notif_type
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
                response = messaging.send(message)
                device.last_notified_at = timezone.now()
                device.save(update_fields=("last_notified_at",))
                successful_responses.append(response)
                logger.log_event(
                    op,
                    log_data=f"Notification sent successfully to device {device.pk}.",
                )

            except Exception as err:
                logger.log_event(
                    op,
                    log_data=(
                        f"Failed to send notification to device {device.pk}: {err}"
                    ),
                    level="ERROR",
                )

        return successful_responses
