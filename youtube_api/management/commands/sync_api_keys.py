"""
Django management command to sync API keys.
"""
from django.core.management.base import BaseCommand
from youtube_api.models import YouTubeAPIKey
from notifier_app.models import GlobalSettings


class Command(BaseCommand):
    help = 'Sync YouTube API keys from GlobalSettings'

    def handle(self, *args, **kwargs):
        # Fix empty key record
        empty_keys = YouTubeAPIKey.objects.filter(key='')
        if empty_keys.exists():
            count = empty_keys.count()
            empty_keys.delete()
            self.stdout.write(self.style.SUCCESS(f'Deleted {count} empty key record(s)'))

        # Get current key from GlobalSettings
        settings = GlobalSettings.get_settings()
        if settings.youtube_api_key:
            # Check if key already exists
            exists = YouTubeAPIKey.objects.filter(key=settings.youtube_api_key).exists()
            if not exists:
                YouTubeAPIKey.objects.create(
                    key=settings.youtube_api_key,
                    name='Primary Key (auto-imported)',
                    is_use=True
                )
                self.stdout.write(self.style.SUCCESS('Imported key from GlobalSettings'))
            else:
                self.stdout.write(self.style.SUCCESS('Key already exists in YouTubeAPIKey'))
        else:
            self.stdout.write(self.style.WARNING('No API key found in GlobalSettings'))
