from apps.core.utils.instagram_client import get_instagram_account_client
from apps.core.utils.instagram_client.exceptions.exceptions import map_instagram_exception


class DownloaderService:
    @staticmethod
    def resolve_media_url(account, url):
        try:
            client = get_instagram_account_client(account.client_settings)
            return client.resolve_media_url(url)
        except Exception as exc:
            mapped_exception = map_instagram_exception(exc)
            if mapped_exception is None:
                raise
            raise mapped_exception from exc
