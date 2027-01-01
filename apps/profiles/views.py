from rest_framework import views, status, generics
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.account.models import InstagramAccount
from apps.account.exceptions import base_response_with_error
from apps.enums import FollowerChangeStatusEnum
from .pagination_classes import StandardFollowersListPagination
from .services import ProfileService
from .models import Following, Follower, FollowerChange, Profile

from .serializers import (
    FollowingSerializer, FollowerSerializer,
    FollowerChangeSerializer, ProfileSerializer,
)

profile_svc = ProfileService()


class ProfileView(views.APIView):
    serializer_class = ProfileSerializer

    def get_queryset(self):
        account = InstagramAccount.objects.get(user=self.request.user)
        return Profile.objects.get(account=account)

    def get(self, request, *args, **kwargs):
        try:
            profile = self.get_queryset()
        except InstagramAccount.DoesNotExist as err:
            return base_response_with_error(str(err), status.HTTP_404_NOT_FOUND)
        except Profile.DoesNotExist as err:
            return base_response_with_error(str(err), status.HTTP_404_NOT_FOUND)
        serializer = ProfileSerializer(instance=profile)
        return Response(serializer.data)


class FollowersView(views.APIView):
    serializer_class = FollowerSerializer
    pagination_class = StandardFollowersListPagination

    def get_queryset(self):
        account = InstagramAccount.objects.get(user=self.request.user)
        return Follower.objects.filter(account=account).order_by("pk")

    def get(self, request, *args, **kwargs):
        try:
            followers = self.get_queryset()
        except InstagramAccount.DoesNotExist:
            return base_response_with_error(
                "Instagram Account Not Found",
                status.HTTP_404_NOT_FOUND,
            )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(followers, request, view=self)
        serializer = self.serializer_class(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class FollowingsView(views.APIView):
    serializer_class = FollowingSerializer
    pagination_class = StandardFollowersListPagination

    def get_queryset(self):
        account = InstagramAccount.objects.get(user=self.request.user)
        return Following.objects.filter(account=account).order_by("pk")

    def get(self, request, *args, **kwargs):
        try:
            followings = self.get_queryset()
        except InstagramAccount.DoesNotExist:
            return base_response_with_error(
                "Instagram Account Not Found",
                status.HTTP_404_NOT_FOUND,
            )

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(followings, request, view=self)
        serializer = self.serializer_class(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class FollowerChangesView(views.APIView):
    serializer_class = FollowerChangeSerializer
    pagination_class = StandardFollowersListPagination

    def get_queryset(self, **kwargs):
        account = InstagramAccount.objects.get(user=self.request.user)

        return FollowerChange.objects.filter(
            account=account,
            **kwargs,
        ).order_by("-created_at", "-pk")

    def get(self, request, *args, **kwargs):
        try:
            change_type = request.query_params.get("change_type")

            allowed_types = {
                FollowerChangeStatusEnum.MUTUAL,
                FollowerChangeStatusEnum.NOT_BACK,
                FollowerChangeStatusEnum.NEW_FOLLOW,
                FollowerChangeStatusEnum.UNFOLLOW,
            }

            if change_type in allowed_types:
                follower_changes = self.get_queryset(
                    change_type=change_type
                )
            else:
                follower_changes = self.get_queryset()

        except InstagramAccount.DoesNotExist:
            return base_response_with_error(
                "Instagram Account Not Found",
                status.HTTP_404_NOT_FOUND,
            )

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(follower_changes, request, view=self)
        serializer = self.serializer_class(page, many=True)
        return paginator.get_paginated_response(serializer.data)
