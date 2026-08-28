"""
Django management command to clean empty API keys.
"""
from django.core.management.base import BaseCommand
from youtube_api.models import YouTubeAPIKey


class Command(BaseCommand):
    help = 'Delete API key records with empty key field'

    def handle(self, *args, **kwargs):
        empty_keys = YouTubeAPIKey.objects.filter(key='')
        if empty_keys.exists():
            count = empty_keys.count()
            empty_keys.delete()
            self.stdout.write(self.style.SUCCESS(f'Deleted {count} empty key record(s)'))
        else:
            self.stdout.write(self.style.SUCCESS('No empty keys found'))
