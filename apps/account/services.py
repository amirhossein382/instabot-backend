# import json

# from django.utils import timezone
from django.contrib.sessions.models import Session
from django.contrib.auth import SESSION_KEY

from django.utils import timezone
from django.contrib.auth import get_user_model
# from rest_framework_simplejwt.tokens import RefreshToken
# from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken

from apps.core.utils.instagram_client import get_instagram_client, get_instagram_account_client
from apps.core.utils.instagram_client.exceptions import exception_mapper


class AccountService:
    User = get_user_model()

    @staticmethod
    def logout_django_by_user(user):
        sessions = Session.objects.filter(expire_date__gte=timezone.now())
        for session in sessions:
            data = session.get_decoded()
            if data.get(SESSION_KEY) == str(user.id):
                session.delete()

    # @staticmethod
    # def force_logout(user):
    #     tokens = OutstandingToken.objects.filter(user=user)
    #     for token in tokens:
    #         try:
    #             BlacklistedToken.objects.get_or_create(token=token)
    #         except Exception as err:
    #             pass

    # @staticmethod
    # def get_tokens_for_user(user):
    #     refresh = RefreshToken.for_user(user)
    #
    #     return {
    #         'refresh': str(refresh),
    #         'access': str(refresh.access_token),
    #     }

    # @staticmethod
    # def block_token(refresh_token):
    #     token = RefreshToken(refresh_token)
    #     token.blacklist()

    @staticmethod
    def login_user_to_instagram(username, password, proxy: str, **kwargs):
        # client = get_instagram_client()
        session = {'uuids': {'phone_id': '6de38136-46fb-4daf-be43-78edbb2c9500',
                             'uuid': '34b16829-baff-4570-b69d-a6c8a28817f5',
                             'client_session_id': 'b27b0c99-af3e-4021-a880-8ba02e719c6b',
                             'advertising_id': '9a2d8ee0-4708-4f1d-ae29-3d462d45a9ab', 'android_device_id':
                                 'android-f82fe3de17830b55', 'request_id': '0e554ea5-038a-4f28-b67f-399b2e3b1bca',
                             'tray_session_id': 'bd93055e-a43b-4723-9fee-f6f943ece1ed'},
                   'mid': 'aU-oFgABAAFug9FqauhwisCICBFW', 'ig_u_rur': None, 'ig_www_claim': None,
                   'authorization_data': {'ds_user_id': '76326479625',
                                          'sessionid': '76326479625%3Af8V2UJDvlGbE18%3A6%3AAYjFwlMdfhE28eAn6XQJRsjzNIuCoEM-oKTjoeJ9EQ'},
                   'cookies': {}, 'last_login': 1766828087.9743724,
                   'device_settings': {'android_version': 26, 'android_release': '8.0.0', 'dpi': '480dpi',
                                       'resolution': '1080x1920', 'manufacturer': 'OnePlus', 'device': 'devitron',
                                       'model': '6T Dev', 'cpu': 'qcom', 'app_version': '269.0.0.18.75',
                                       'version_code': '314665256'},
                   'user_agent': 'Instagram 269.0.0.18.75 Android (26/8.0.0; 480dpi; 1080x1920; OnePlus; 6T Dev; devitron; qcom; en_US; 314665256)',
                   'country': 'US', 'country_code': 1, 'locale': 'en_US', 'timezone_offset': -14400}
        # try:
        #     client.login(username, password, proxy, **kwargs)
        # except Exception as exc:
        #     exception_mapper(exc)
        return get_instagram_account_client(session, proxy)
