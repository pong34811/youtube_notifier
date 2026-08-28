"""
Signals for YouTube API key rotation and quota management.
"""
import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from googleapiclient.errors import HttpError
from .models import YouTubeAPIKey
from notifier_app.models import GlobalSettings

logger = logging.getLogger(__name__)


@receiver(post_save, sender=YouTubeAPIKey)
def on_api_key_saved(sender, instance, created, **kwargs):
    """
    When an API key is created or saved, update the global settings
    to use the first active key.
    """
    if created:
        logger.info(f"New YouTube API key added: {instance.key[:10]}...")


@receiver(post_delete, sender=YouTubeAPIKey)
def on_api_key_deleted(sender, instance, **kwargs):
    """
    When an API key is deleted, check if it was the active one
    and update global settings accordingly.
    """
    settings = GlobalSettings.get_settings()
    if settings.youtube_api_key == instance.key:
        active_keys = YouTubeAPIKey.objects.filter(is_use=True)
        if active_keys.exists():
            settings.youtube_api_key = active_keys.first().key
            settings.save()
            logger.info("Active API key was deleted, switched to next active key.")
        else:
            settings.youtube_api_key = ''
            settings.save()
            logger.warning("All API keys deleted. YouTube API disabled.")
