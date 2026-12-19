from django.db import models

from apps.account.models import InstagramAccount
from apps.core.models import BaseInstagramUser, BaseTimeStampedModel
from apps.enums import FollowerChangeStatusEnum, PostTypeEnum


class Profile(BaseInstagramUser):
    account = models.OneToOneField(InstagramAccount, on_delete=models.CASCADE, related_name="profile")
    user_pk = models.BigIntegerField(unique=True, db_index=True)
    external_url = models.URLField(null=True, blank=True)
    media_count = models.IntegerField(default=0)
    follower_count = models.IntegerField(default=0)
    following_count = models.IntegerField(default=0)
    biography = models.TextField(blank=True, null=True)
    is_private = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    is_business = models.BooleanField(default=False)

    def __str__(self):
        return self.username


class Follower(BaseInstagramUser):
    account = models.ForeignKey(InstagramAccount, on_delete=models.CASCADE, related_name="followers")
    user_pk = models.BigIntegerField(db_index=True)

    class Meta:
        unique_together = (('account', 'user_pk'),)


class Following(BaseInstagramUser):
    account = models.ForeignKey(InstagramAccount, on_delete=models.CASCADE, related_name="followings")
    user_pk = models.BigIntegerField(db_index=True)

    class Meta:
        unique_together = (('account', 'user_pk'),)


class FollowerChange(BaseInstagramUser):
    account = models.ForeignKey(InstagramAccount, on_delete=models.CASCADE, related_name="follower_changes")
    user_pk = models.BigIntegerField(db_index=True)
    change_type = models.CharField(max_length=20, choices=FollowerChangeStatusEnum.CHOICES)

    class Meta:
        unique_together = (("account", "user_pk", "change_type"),)
        ordering = ('-created_at',)


class Post(BaseTimeStampedModel):
    account = models.ForeignKey(InstagramAccount, on_delete=models.CASCADE, related_name="posts")
    media_pk = models.BigIntegerField(db_index=True)
    media_type = models.PositiveSmallIntegerField(choices=PostTypeEnum.CHOICES)
    media_url = models.URLField(null=True, blank=True, max_length=1000)
    media_resources = models.JSONField(null=True, blank=True, default=list)
    caption = models.TextField(blank=True)
    taken_at = models.DateTimeField()
    like_count = models.IntegerField(default=0)
    comment_count = models.IntegerField(default=0)
    view_count = models.IntegerField(default=0)

    class Meta:
        unique_together = (("account", "media_pk"),)
        ordering = ('-created_at',)
