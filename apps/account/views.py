# import json

from django.contrib.auth import get_user_model, login, logout
# from django.contrib.auth.signals import user_logged_in, user_logged_out
# from django.contrib.auth import get_user_model

from django.contrib.auth.hashers import make_password
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils.timezone import now
from rest_framework.response import Response
from rest_framework import status
from rest_framework import permissions
from rest_framework.views import APIView

from apps.core.utils import Logger, encrypt_client_settings
from apps.core.utils.instagram_client.exceptions.exceptions import InstagramError
from apps.profiles.services import ProfileService
from apps.proxy.services import ProxyService
from .constants import INITIALIZATION_STALE_AFTER
from .models import InstagramAccount
from .serializers import LoginSerializer
from .services import AccountService
from .exceptions import base_response_with_error
from .tasks import initialize_instagram_account

account_svc = AccountService()
profile_svc = ProfileService()
proxy_svc = ProxyService()
User = get_user_model()
_logger = Logger()


class LoginAPIView(APIView):
    serializer_class = LoginSerializer
    permission_classes = (permissions.AllowAny,)

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        # proxy, err = proxy_svc.get_valid_proxy()

        # if proxy:
        # _logger.log_event(
        #     self.__class__.__name__,
        #     f"username: {serializer.validated_data["username"]}, password: {serializer.validated_data["password"]}"
        # )
        try:
            client = account_svc.login_user_to_instagram(
                username=serializer.validated_data["username"],
                password=serializer.validated_data["password"],
                device=serializer.validated_data["device_settings"],
                # proxy=proxy.proxy,
            )
        except InstagramError as exc:
            status_code = getattr(exc, "status_code", 500)
            return base_response_with_error(str(exc), _status=status_code)
        except Exception as exc:
            exc_cls = exc.__class__.__name__
            _logger.log_event(
                self.__class__.__name__, log_data=f"Login {exc_cls} error: {exc}",
                level="WARNING"
            )
            return base_response_with_error("Internal server error!.", _status=500)
        else:
            with transaction.atomic():
                user, created = User.objects.update_or_create(
                    username=serializer.validated_data["username"],
                    defaults={
                        "password": make_password(
                            serializer.validated_data["password"]
                        ),
                    }
                )
                account, account_created = InstagramAccount.objects.update_or_create(
                    user=user,
                    defaults={
                        "client_settings": encrypt_client_settings(client.get_session()),
                        # "internal_proxy": proxy
                    },
                    create_defaults={
                        "client_settings": encrypt_client_settings(client.get_session()),
                        # "internal_proxy": proxy
                    }
                )
            if created:
                user.full_clean()
                user.save()

            if account_created:
                account.save()

            # tokens = account_svc.get_tokens_for_user(user)
            # user_logged_in.send(sender=user.__class__, request=request, user=user)
            # return Response(data=tokens, status=status.HTTP_201_CREATED)
            login(request=request, user=user)
            return Response(data="Logged in success")

        # else:
        #     if err is None:
        #         return base_response_with_error(
        #             f"Account does not have a proxy.", _status=status.HTTP_401_UNAUTHORIZED
        #         )
        #     else:
        #         return base_response_with_error(
        #             f"Proxy error --> {str(err)}", _status=status.HTTP_401_UNAUTHORIZED
        #         )


class LogoutAPIView(APIView):

    def post(self, *args, **kwargs):
        _logger.log_event(self.__class__.__name__, log_data="user logged out")
        logout(self.request)
        return Response({"detail": "Logged out successfully."}, status=status.HTTP_200_OK)
        # try:
        #     refresh_token = request.data["refresh"]
        #     account_svc.block_token(refresh_token)
        # except KeyError:
        #     return Response({"detail": "Refresh token required."}, status=status.HTTP_400_BAD_REQUEST)
        # except TokenError:
        #     return Response({"detail": "Invalid token."}, status=status.HTTP_400_BAD_REQUEST)
        # user_logged_out.send(sender=user.__class__, request=request, user=request.user)
        # return Response({"detail": "Logout successful."}, status=status.HTTP_200_OK)


class AccountInitialAPIView(APIView):

    def post(self, request, *args, **kwargs):
        with transaction.atomic():
            account = get_object_or_404(
                InstagramAccount.objects.select_for_update(),
                user=request.user,
            )

            if account.is_initialized:
                return Response(
                    {
                        "status": InstagramAccount.InitializationStatus.COMPLETED
                    },
                    status=status.HTTP_200_OK,
                )

            current_status = account.initialization_status

            if current_status == InstagramAccount.InitializationStatus.PENDING:
                return Response(
                    {"status": current_status},
                    status=status.HTTP_202_ACCEPTED,
                )

            if current_status == InstagramAccount.InitializationStatus.RUNNING:
                started_at = account.initialization_started_at

                is_stale = (
                        started_at is None
                        or started_at <= now() - INITIALIZATION_STALE_AFTER
                )

                if not is_stale:
                    return Response(
                        {"status": current_status},
                        status=status.HTTP_202_ACCEPTED,
                    )

                _logger.log_event(
                    self.__class__.__name__,
                    f"Stale initialization detected for account {account.pk}. Restarting.",
                    level="WARNING",
                )

            account.initialization_status = (
                InstagramAccount.InitializationStatus.PENDING
            )
            account.initialization_started_at = None
            account.initialization_error = ""

            account.save(update_fields=(
                "initialization_status",
                "initialization_started_at",
                "initialization_error",
            ))

            account_id = account.pk

            def enqueue_initialization():
                try:
                    initialize_instagram_account.delay(account_id)

                except Exception as exc:
                    InstagramAccount.objects.filter(
                        pk=account_id,
                        initialization_status=(
                            InstagramAccount.InitializationStatus.PENDING
                        ),
                    ).update(
                        initialization_status=(
                            InstagramAccount.InitializationStatus.FAILED
                        ),
                        initialization_started_at=None,
                        initialization_error=(
                            "Initialization could not be queued. Please try again."
                        ),
                    )

                    _logger.log_event(
                        self.__class__.__name__,
                        f"Could not enqueue initialization: {type(exc).__name__}",
                        level="ERROR",
                    )
                    raise

            transaction.on_commit(enqueue_initialization)

        return Response(
            {
                "status": InstagramAccount.InitializationStatus.PENDING
            },
            status=status.HTTP_202_ACCEPTED,
        )


class AccountInitializationStatusAPIView(APIView):
    def get(self, request, *args, **kwargs):
        account = get_object_or_404(InstagramAccount, user=request.user)
        initialization_status = (
            InstagramAccount.InitializationStatus.COMPLETED
            if account.is_initialized
            else account.initialization_status
        )
        return Response(
            {
                "status": initialization_status,
                "is_initialized": account.is_initialized,
                "error": account.initialization_error or None,
            },
            status=status.HTTP_200_OK,
        )
