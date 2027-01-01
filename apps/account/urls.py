from django.urls import path

from .views import (
    LoginAPIView,
    LogoutAPIView,
    AccountInitialAPIView,
    AccountInitializationStatusAPIView,
)

urlpatterns = [
    path("login/", LoginAPIView.as_view(), name="login"),
    path("logout/", LogoutAPIView.as_view(), name="logout"),
    path("initial/status/", AccountInitializationStatusAPIView.as_view(), name="initial-status"),
    path("initial/", AccountInitialAPIView.as_view(), name="initial"),
]
