from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.response import Response

from apps.account.models import InstagramAccount
from .serializers import NotificationSerializer, PushNotifDeviceSerializer
from .models import Notification, PushNotifDevice
from .pagination_classes import NotificationPagination
from ..account.exceptions import base_response_with_error


class NotificationListAPIView(APIView):
    serializer_class = NotificationSerializer
    pagination_class = NotificationPagination

    def get_queryset(self):
        account = InstagramAccount.objects.get(user=self.request.user)
        return Notification.objects.filter(account=account)

    def get(self, request, *args, **kwargs):
        try:
            notifications = self.get_queryset()
        except InstagramAccount.DoesNotExist:
            return base_response_with_error(msg="Instagram Account Not Found", _status=status.HTTP_404_NOT_FOUND)

        serializer = self.serializer_class(notifications, many=True)
        unread_ids = notifications.filter(is_read=False).values_list("id", flat=True)
        if unread_ids:
            Notification.objects.filter(id__in=unread_ids).update(is_read=True)

        return Response(serializer.data, status=status.HTTP_200_OK)


class PushNotifDeviceAPIView(APIView):
    serializer_class = PushNotifDeviceSerializer

    def get_account(self):
        return get_object_or_404(InstagramAccount, user=self.request.user)

    def get_queryset(self):
        return PushNotifDevice.objects.filter(account=self.get_account())

    def post(self, request, *args, **kwargs):
        account = self.get_account()

        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(account=account)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )

    def patch(self, request, *args, **kwargs):
        instance = get_object_or_404(self.get_queryset(), pk=kwargs["pk"])

        serializer = self.serializer_class(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, *args, **kwargs):
        instance = get_object_or_404(
            self.get_queryset(),
            pk=kwargs["pk"]
        )

        instance.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)
