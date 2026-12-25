from django.urls import path

from .views import DownloaderUrlResolverAPIView

urlpatterns = [
    path(
        "",
        DownloaderUrlResolverAPIView.as_view(),
        name="downloader-url-resolver",
    ),
]
