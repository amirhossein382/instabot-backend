from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response

from apps.account.models import InstagramAccount
from .serializers import NotificationSerializer, PushNotifDeviceSerializer
from .models import Notification, PushNotifDevice
from .pagination_classes import NotificationPagination
from ..account.exceptions import base_response_with_error

from rest_framework.generics import ListAPIView
from rest_framework.exceptions import NotFound


class NotificationListAPIView(ListAPIView):
    serializer_class = NotificationSerializer
    pagination_class = NotificationPagination

    def get_queryset(self):
        try:
            self.account = InstagramAccount.objects.get(
                user=self.request.user
            )
        except InstagramAccount.DoesNotExist:
            raise NotFound("Instagram Account Not Found")

        return (
            Notification.objects
            .filter(account=self.account)
            .order_by("-created_at", "-id")
        )

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)

        notifications = page if page is not None else queryset

        unread_notifications = [
            notification for notification in notifications if not notification.is_read
        ]
        if unread_notifications:
            unread_ids = [notification.pk for notification in unread_notifications]
            Notification.objects.filter(
                account=self.account,
                pk__in=unread_ids,
                is_read=False,
            ).update(is_read=True)

            # Synchronize cached instances with the database state.
            for notification in unread_notifications:
                notification.is_read = True

        serializer = self.get_serializer(notifications, many=True)

        if page is not None:
            return self.get_paginated_response(serializer.data)

        return Response(serializer.data)


class PushNotifDeviceAPIView(APIView):
    serializer_class = PushNotifDeviceSerializer

    def get_account(self):
        return get_object_or_404(InstagramAccount, user=self.request.user)

    def get_queryset(self):
        return PushNotifDevice.objects.filter(
            account=self.get_account()
        )

    def post(self, request, *args, **kwargs):
        account = self.get_account()
        token = request.data.get("token")
        instance = None
        if isinstance(token, str) and token:
            instance = PushNotifDevice.objects.filter(
                token=token
            ).first()

            # A token already assigned to another account
            # must not be silently transferred.
            if instance and instance.account_id != account.pk:
                return Response(
                    {
                        "detail": "This device token is already registered to another account."
                    },
                    status=status.HTTP_409_CONFLICT,
                )

        serializer = self.serializer_class(instance=instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(account=account, is_active=True)
        return Response(
            serializer.data,
            status=(
                status.HTTP_200_OK
                if instance
                else status.HTTP_201_CREATED
            ),
        )
