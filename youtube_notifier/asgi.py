"""
ASGI config for youtube_notifier project.
"""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'youtube_notifier.settings')

application = get_asgi_application()