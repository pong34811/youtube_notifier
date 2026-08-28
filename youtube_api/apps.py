"""
App configuration for YouTube API management.
"""
from django.apps import AppConfig


class YoutubeApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'youtube_api'
    verbose_name = 'YouTube API Keys'

    def ready(self):
        """Import signals when app is ready."""
        import youtube_api.signals  # noqa
