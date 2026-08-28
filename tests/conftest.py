"""
Pytest fixtures for Django project.
Provides shared test data and helpers.
"""
import pytest
from django.test import override_settings


@pytest.fixture(scope='session')
def django_db_setup():
    """Session-level database setup."""
    pass


@pytest.fixture
def settings_model():
    """Create a GlobalSettings instance for testing."""
    from notifier_app.models import GlobalSettings
    s, created = GlobalSettings.objects.get_or_create(pk=1)
    s.youtube_api_key = 'test-key-123'
    s.facebook_page_id = '123456789'
    s.facebook_access_token = 'test-token-abc'
    s.facebook_api_version = 'v18.0'
    s.discord_webhook_url = 'https://discord.com/api/webhooks/test/123'
    s.discord_username = 'Test Bot'
    s.monitoring_enabled = True
    s.youtube_poll_interval = 300
    s.save()
    return s


@pytest.fixture
def test_channel():
    """Create a YouTubeChannel for testing."""
    from notifier_app.models import YouTubeChannel
    return YouTubeChannel.objects.create(
        name='Test Channel',
        channel_id='UCtestchannel123',
        active=True,
    )


@pytest.fixture
def video_preset():
    """Create a PostPreset for video events."""
    from notifier_app.models import PostPreset
    return PostPreset.objects.create(
        name='Video Preset',
        event_type='video',
        template='{title}\n{url}\nChannel: {channel}',
        is_active=True,
    )


@pytest.fixture
def live_preset():
    """Create a PostPreset for live events."""
    from notifier_app.models import PostPreset
    return PostPreset.objects.create(
        name='Live Preset',
        event_type='live',
        template='🔴 LIVE: {title}\n{url}\nChannel: {channel}',
        is_active=True,
    )


@pytest.fixture
def test_video_data():
    """Return sample video data dict."""
    return {
        'id': 'dQw4w9WgXcQ',
        'title': 'Test Video Title',
        'description': 'This is a test video description',
        'published_at': '2026-08-28T10:00:00Z',
        'channel_id': 'UCtestchannel123',
        'channel_title': 'Test Channel',
        'channel_name': 'Test Channel',
        'url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
    }


@pytest.fixture
def sample_playlist_response():
    """Return a mock YouTube playlistItems.list response."""
    return {
        'items': [
            {
                'snippet': {
                    'title': 'New Video 1',
                    'description': 'Description 1',
                    'publishedAt': '2026-08-28T12:00:00Z',
                    'channelTitle': 'Test Channel',
                    'resourceId': {'videoId': 'video1_id'},
                }
            },
            {
                'snippet': {
                    'title': 'Old Video',
                    'description': 'Description 2',
                    'publishedAt': '2020-01-01T12:00:00Z',
                    'channelTitle': 'Test Channel',
                    'resourceId': {'videoId': 'old_video_id'},
                }
            },
        ]
    }


@pytest.fixture
def sample_channel_response():
    """Return a mock YouTube channels.list response."""
    return {
        'items': [
            {
                'contentDetails': {
                    'relatedPlaylists': {
                        'uploads': 'UUtestchannel123'
                    }
                }
            }
        ]
    }


@pytest.fixture
def sample_live_response():
    """Return a mock YouTube search.list response for live streams."""
    return {
        'items': [
            {
                'id': {'videoId': 'live_stream_1'},
                'snippet': {
                    'title': 'Live Test Stream',
                    'description': 'Going live now!',
                    'publishedAt': '2026-08-28T13:00:00Z',
                    'channelTitle': 'Test Channel',
                }
            }
        ]
    }


@pytest.fixture
def empty_response():
    """Return an empty API response."""
    return {'items': []}


@pytest.fixture
def mock_settings_data():
    """Return raw settings dict (without Django model)."""
    return {
        'youtube_api_key': 'test-key',
        'youtube_poll_interval': 300,
        'facebook_page_id': '111',
        'facebook_access_token': 'token',
        'facebook_api_version': 'v18.0',
        'discord_webhook_url': 'https://discord.com/api/webhooks/x/y',
        'discord_username': 'TestBot',
        'monitoring_enabled': True,
    }


@pytest.fixture(autouse=True)
def clean_db_after_each(transactional_db):
    """Clean database tables after each test to avoid state leakage."""
    from django.core.management import call_command
    yield
    # Flush all data after each test
    call_command('flush', '--no-input', verbosity=0)
