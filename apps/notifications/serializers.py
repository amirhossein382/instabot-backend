from rest_framework import serializers

from .models import Notification, PushNotifDevice


class NotificationTypeSerializer(serializers.Serializer):
    profile_pic_url = serializers.URLField(max_length=1000, required=False)
    full_name = serializers.CharField(max_length=100, required=False)
    username = serializers.CharField(max_length=100)


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = (
            "id",
            "title",
            "profile",
            "type",
            "message",
            "is_read",
            "created_at",
        )
        read_only_fields = fields


class PushNotifDeviceSerializer(serializers.ModelSerializer):
    account = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = PushNotifDevice
        fields = (
            "id",
            "account",
            "token",
            "is_active",
        )
        read_only_fields = ("id", "account")
