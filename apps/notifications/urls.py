from django.urls import path

from .views import NotificationListAPIView, PushNotifDeviceAPIView

urlpatterns = (
    path("", NotificationListAPIView.as_view(), name="notifications"),
    path("devices/", PushNotifDeviceAPIView.as_view(), name="push-notif-device-create"),
    path("devices/<int:pk>/", PushNotifDeviceAPIView.as_view(), name="push-notif-device-detail"),
)
