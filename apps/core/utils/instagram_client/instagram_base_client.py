import re
import time
import random
from abc import ABC, abstractmethod

from apps.enums import UrlTypeEnum


class InstagramBaseClient(ABC):
    _INSTAGRAM_URL_PATTERNS = {
        UrlTypeEnum.POST: re.compile(r"https?://(?:www\.)?instagram\.com/(?:p|reel|tv)/[A-Za-z0-9_-]+"),
        UrlTypeEnum.STORY: re.compile(r"https?://(?:www\.)?instagram\.com/stories/[^/]+/\d+"),
    }

    def _detect_instagram_url_type(self, url: str):
        if self._INSTAGRAM_URL_PATTERNS[UrlTypeEnum.POST].match(url):
            return UrlTypeEnum.POST
        elif self._INSTAGRAM_URL_PATTERNS[UrlTypeEnum.STORY].match(url):
            return UrlTypeEnum.STORY
        return UrlTypeEnum.UNKNOWN

    @staticmethod
    def _clean_url(value):
        return str(value) if value is not None else None

    def _clean_user_object(self, user):
        return {
            "user_pk": int(user.pk),
            "username": user.username,
            "full_name": user.full_name,
            "profile_pic_url": self._clean_url(user.profile_pic_url),
        }

    def _clean_profile_object(self, data):
        data["user_pk"] = int(data["pk"])
        data["profile_pic_url"] = str(data["profile_pic_url"])
        return {
            "user_pk": int(data["pk"]),
            "username": data["username"],
            "full_name": data["full_name"],
            "profile_pic_url": self._clean_url(data.get("profile_pic_url")),
            "external_url": self._clean_url(data.get("external_url")),
            "media_count": data["media_count"],
            "follower_count": data["follower_count"],
            "following_count": data["following_count"],
            "biography": data["biography"],
            "is_private": data["is_private"],
            "is_verified": data["is_verified"],
            "is_business": data["is_business"],
        }

    @staticmethod
    def _clean_media_object(media):
        return {
            "media_pk": getattr(media, "pk"),
            "media_type": getattr(media, "media_type"),
            "media_url": getattr(media, "video_url") or getattr(media, "thumbnail_url"),
            "media_resources": [r.get("video_url") or r.get("thumbnail_url") for r in getattr(media, "resources", [])],
            "caption": getattr(media, "caption_text"),
            "taken_at": getattr(media, "taken_at"),
            "like_count": getattr(media, "like_count"),
            "comment_count": getattr(media, "comment_count"),
            "view_count": getattr(media, "view_count"),
        }

    @staticmethod
    def _do_sleep(start_time=6, end_time=20):
        sleep_time = random.uniform(start_time, end_time)
        print(f"Sleeping for {sleep_time}")
        time.sleep(sleep_time)

    def _normalize_requests(self, users, client):
        if random.choice([True, False, False]):
            print("Normalizing requests..")
            check_profile_count = random.randint(1, 3)
            random_users_to_check_profile = random.sample(users, check_profile_count)
            for user in random_users_to_check_profile:
                self._do_sleep()
                client.user_info(str(user.user_id), use_cache=False)
            print("Requests normalized.")

    @abstractmethod
    def __init__(self, settings: dict | None = None, proxy: str | None = None):
        """
        __init__ method has to get just settings and proxy params

        params:
            settings: settings of session.
            proxy: proxy for client.
        """
        pass

    @abstractmethod
    def get_account_client(self, settings, proxy):
        """Get account client"""
        raise NotImplementedError

    @property
    @abstractmethod
    def get_user_id(self):
        """Return user id"""
        raise NotImplementedError

    @abstractmethod
    def get_session(self) -> dict:
        """Return JSON serializable session."""
        raise NotImplementedError

    @abstractmethod
    def set_session(self, session_data: dict):
        """Load saved session."""
        raise NotImplementedError

    @abstractmethod
    def set_proxy(self, proxy: str):
        """Set proxy to each client."""
        raise NotImplementedError

    @abstractmethod
    def load_profile(self, account, **kwargs):
        """Return dict: self.__clean_profile_object"""
        raise NotImplementedError

    @abstractmethod
    def load_followers_in_chunk(self, account, **kwargs):
        """Return list of dict: self._clean_user_object"""
        raise NotImplementedError

    @abstractmethod
    def load_followings_in_chunk(self, account, **kwargs):
        """Return list of dict: self._clean_user_object"""
        raise NotImplementedError

    @abstractmethod
    def resolve_media_url(self, url: str) -> dict:
        """
        Resolves Instagram post or story URLs and returns media URLs.
        Return:
            dict: {"type": urls}
        """
        raise NotImplementedError

    @abstractmethod
    def get_user_posts_in_chunk(self):
        """
        Get user posts in chunk
        """
        raise NotImplementedError

    @abstractmethod
    def login(self, username: str, password: str, proxy: str, **kwargs):
        """Login user to instagram"""
        raise NotImplementedError

    @abstractmethod
    def logout(self, username: str, password: str):
        """Logout user from instagram"""
        raise NotImplementedError
