"""
YouTube monitor module.
Reads configuration from the Django database instead of a config file.
"""

import time
import threading
import logging
from typing import Callable, Optional
from datetime import datetime

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .models import GlobalSettings, YouTubeChannel, PostPreset, NotificationLog, PostedContent, ChannelCheckLog
try:
    from youtube_api.models import YouTubeAPIKey
except ImportError:
    YouTubeAPIKey = None

logger = logging.getLogger(__name__)


class YouTubeMonitor:
    """
    Monitors YouTube channels for new videos and live streams.
    Configuration is read from the Django database (managed via Django admin).
    """

    def __init__(self):
        self._stop_event = threading.Event()
        self._thread = None
        self._trigger_event = threading.Event()
        self._youtube = None
        self._current_key = None
        self._last_check_times = {}  # channel_id -> last check datetime

    def reload_settings(self):
        """
        Called when settings change. Restarts the monitor if needed.
        """
        # Reset the YouTube API client (in case API key changed)
        self._youtube = None

    def _get_youtube_client(self):
        """Build a YouTube API client using the current API key from settings."""
        settings = GlobalSettings.get_settings()
        if not settings.youtube_api_key:
            return None
        if self._youtube is None or self._current_key != settings.youtube_api_key:
            self._youtube = build('youtube', 'v3', developerKey=settings.youtube_api_key)
            self._current_key = settings.youtube_api_key
        return self._youtube

    def _try_rotate_key(self, error):
        """Try to rotate to next active API key when quota exceeded."""
        if not YouTubeAPIKey:
            return False

        current_key = GlobalSettings.get_settings().youtube_api_key
        try:
            # Find next active key
            next_key = YouTubeAPIKey.objects.filter(
                is_use=True
            ).exclude(key=current_key).order_by('created_at').first()

            if next_key:
                # Mark current key as inactive to prevent immediate re-use
                YouTubeAPIKey.objects.filter(key=current_key).update(is_use=False)
                # Activate next key
                next_key.rotate_in()
                GlobalSettings.get_settings().youtube_api_key = next_key.key
                GlobalSettings.get_settings().save()
                # Reset client to use new key
                self._youtube = None
                self._current_key = None
                logger.info(f"Rotated API key from {current_key[:10]}... to {next_key.key[:10]}...")
                return True
            else:
                logger.error(f"No more active API keys available for rotation")
                return False
        except Exception as e:
            logger.error(f"Error rotating API key: {e}")
            return False

    def start(self):
        """Start the monitoring thread."""
        if self._thread and self._thread.is_alive():
            logger.warning("Monitor already running")
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True, name='youtube-monitor')
        self._thread.start()
        logger.info("YouTube monitor started")

    def stop(self):
        """Stop the monitoring thread."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("YouTube monitor stopped")

    def trigger_check_now(self):
        """Wake the loop immediately for an immediate check."""
        self._trigger_event.set()

    def _monitor_loop(self):
        """Main monitoring loop."""
        # Lazy import to avoid circular imports
        from .facebook_poster import FacebookPoster
        from .discord_logger import DiscordLogger

        while not self._stop_event.is_set():
            try:
                settings = GlobalSettings.get_settings()

                if not settings.monitoring_enabled:
                    self._wait(self._stop_event, timeout=30)
                    continue

                if not settings.youtube_api_key:
                    logger.warning("YouTube API key not configured. Waiting...")
                    self._wait(self._stop_event, timeout=60)
                    continue

                # Initialize clients
                facebook_poster = FacebookPoster(settings)
                discord_logger = DiscordLogger(settings)

                # Check each active channel
                channels = YouTubeChannel.objects.filter(active=True)
                for channel in channels:
                    if self._stop_event.is_set():
                        break
                    try:
                        self._check_channel(channel, facebook_poster, discord_logger)
                    except Exception as e:
                        logger.exception(f"Error checking channel {channel.name}")
                        self._log(
                            log_type='error',
                            status='failed',
                            title=f"Error checking {channel.name}",
                            message=str(e),
                            youtube_channel=channel,
                            discord_logger=discord_logger
                        )

                # Wait for next interval or trigger
                self._wait(self._stop_event, self._trigger_event, timeout=settings.youtube_poll_interval)
                self._trigger_event.clear()

            except Exception as e:
                logger.exception("Error in monitor loop")
                self._wait(self._stop_event, timeout=60)

    def _wait(self, stop_event: threading.Event, trigger_event: Optional[threading.Event] = None, timeout: int = 1):
        """
        Wait until timeout, but wake up immediately if stop_event (or trigger_event) is set.
        Polls every second for responsiveness.
        """
        deadline = time.time() + timeout
        while time.time() < deadline:
            if stop_event.is_set():
                return
            if trigger_event and trigger_event.is_set():
                return
            time.sleep(1)

    def _check_channel(self, channel: YouTubeChannel, facebook_poster, discord_logger):
        """Check a single YouTube channel for new videos and live streams."""
        start_time = datetime.now()
        youtube = self._get_youtube_client()
        if not youtube:
            ChannelCheckLog.objects.create(
                youtube_channel=channel,
                status='failed',
                error_message='YouTube API client not available'
            )
            return

        # Get the channel's uploads playlist
        try:
            channel_response = youtube.channels().list(
                part='contentDetails',
                id=channel.channel_id
            ).execute()
        except HttpError as e:
            if e.resp.status == 429:
                logger.warning(f"YouTube API quota exceeded for channel {channel.name}, trying to rotate key...")
                if self._try_rotate_key(e):
                    # Try again with new key
                    try:
                        youtube = self._get_youtube_client()
                        channel_response = youtube.channels().list(
                            part='contentDetails',
                            id=channel.channel_id
                        ).execute()
                    except HttpError as e2:
                        logger.error(f"YouTube API error after rotation for channel {channel.name}: {e2}")
                        return
                else:
                    logger.error(f"No more API keys available for channel {channel.name}")
                    return
            else:
                logger.error(f"YouTube API error for channel {channel.name}: {e}")
                return

        if not channel_response.get('items'):
            logger.warning(f"No channel found with ID: {channel.channel_id}")
            return

        uploads_playlist_id = channel_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']

        # Check for new videos
        try:
            playlist_response = youtube.playlistItems().list(
                part='snippet',
                playlistId=uploads_playlist_id,
                maxResults=5
            ).execute()
        except HttpError as e:
            logger.error(f"YouTube API error for playlist {uploads_playlist_id}: {e}")
            return

        # Get the last check time for this channel (default to 1 hour ago)
        last_check = self._last_check_times.get(channel.channel_id)
        if last_check is None:
            from datetime import timedelta
            last_check = datetime.now() - timedelta(hours=1)

        for item in playlist_response.get('items', []):
            snippet = item['snippet']
            published_at = datetime.strptime(snippet['publishedAt'], '%Y-%m-%dT%H:%M:%SZ')

            if published_at <= last_check:
                continue

            video_id = item['snippet']['resourceId']['videoId']
            video_data = {
                'id': video_id,
                'title': snippet['title'],
                'description': snippet['description'],
                'published_at': published_at,
                'channel_id': channel.channel_id,
                'channel_title': snippet['channelTitle'],
                'channel_name': channel.name,
                'url': f"https://www.youtube.com/watch?v={video_id}"
            }

            self._handle_new_video(video_data, channel, facebook_poster, discord_logger)

        # Count new videos found (only new videos since last_check)
        videos_found = 0
        for item in playlist_response.get('items', []):
            snippet = item['snippet']
            published_at = datetime.strptime(snippet['publishedAt'], '%Y-%m-%dT%H:%M:%SZ')
            if published_at > last_check:
                videos_found += 1

        # Update last check time
        self._last_check_times[channel.channel_id] = datetime.now()

        # Check for active live streams
        live_found = 0
        try:
            search_response = youtube.search().list(
                part='snippet',
                channelId=channel.channel_id,
                eventType='live',
                type='video'
            ).execute()
        except HttpError as e:
            if e.resp.status == 429:
                logger.warning(f"YouTube API quota exceeded searching live streams, trying to rotate key...")
                if self._try_rotate_key(e):
                    try:
                        youtube = self._get_youtube_client()
                        search_response = youtube.search().list(
                            part='snippet',
                            channelId=channel.channel_id,
                            eventType='live',
                            type='video'
                        ).execute()
                    except HttpError as e2:
                        logger.error(f"YouTube API error after rotation for live search: {e2}")
                        ChannelCheckLog.objects.create(
                            youtube_channel=channel,
                            status='failed',
                            videos_found=videos_found,
                            live_streams_found=live_found,
                            error_message=str(e2)
                        )
                        return
                else:
                    logger.error(f"No more API keys available for live stream search")
                    return
            else:
                logger.error(f"YouTube API error searching live streams: {e}")
                ChannelCheckLog.objects.create(
                    youtube_channel=channel,
                    status='failed',
                    videos_found=videos_found,
                    live_streams_found=live_found,
                    error_message=str(e)
                )
                return

        for item in search_response.get('items', []):
            snippet = item['snippet']
            video_id = item['id']['videoId']
            live_found += 1
            video_data = {
                'id': video_id,
                'title': snippet['title'],
                'description': snippet['description'],
                'published_at': datetime.strptime(snippet['publishedAt'], '%Y-%m-%dT%H:%M:%SZ'),
                'channel_id': channel.channel_id,
                'channel_title': snippet['channelTitle'],
                'channel_name': channel.name,
                'url': f"https://www.youtube.com/watch?v={video_id}"
            }

            self._handle_new_live_stream(video_data, channel, facebook_poster, discord_logger)

        # Record check log
        ChannelCheckLog.objects.create(
            youtube_channel=channel,
            status='success',
            videos_found=videos_found,
            live_streams_found=live_found,
        )

    def _handle_new_video(self, video_data: dict, channel: YouTubeChannel, facebook_poster, discord_logger):
        """Handle a new video: check for duplicates, post to Facebook, log, notify Discord."""
        # Check if already posted
        if PostedContent.objects.filter(content_type='video', youtube_id=video_data['id']).exists():
            logger.debug(f"Already posted video: {video_data['title']}")
            return

        # Get the active preset for videos
        preset = PostPreset.objects.filter(event_type='video', is_active=True).first()
        if not preset:
            logger.warning("No active video preset found. Skipping post.")
            self._log('video', 'skipped', video_data['title'],
                     "No active video preset configured.", channel, discord_logger)
            return

        message = preset.render(video_data)

        # Get YouTube thumbnail URL
        thumbnail_url = f"https://img.youtube.com/vi/{video_data['id']}/maxresdefault.jpg"

        # Post to Facebook with thumbnail
        success = facebook_poster.post(message, image_url=thumbnail_url)
        status = 'success' if success else 'failed'

        # Save posted content record
        if success:
            PostedContent.objects.update_or_create(
                content_type='video',
                youtube_id=video_data['id'],
                defaults={
                    'title': video_data['title'],
                    'url': video_data['url'],
                    'channel': channel,
                    'facebook_post_id': getattr(facebook_poster, 'last_post_id', ''),
                }
            )

        # Log
        self._log(
            log_type='video',
            status=status,
            title=video_data['title'],
            message=message,
            youtube_channel=channel,
            discord_logger=discord_logger
        )

    def _handle_new_live_stream(self, video_data: dict, channel: YouTubeChannel, facebook_poster, discord_logger):
        """Handle a new live stream."""
        # Check if already posted
        if PostedContent.objects.filter(content_type='live', youtube_id=video_data['id']).exists():
            logger.debug(f"Already posted live stream: {video_data['title']}")
            return

        preset = PostPreset.objects.filter(event_type='live', is_active=True).first()
        if not preset:
            logger.warning("No active live stream preset found. Skipping post.")
            self._log('live', 'skipped', video_data['title'],
                     "No active live stream preset configured.", channel, discord_logger)
            return

        message = preset.render(video_data)

        # Get YouTube thumbnail URL
        thumbnail_url = f"https://img.youtube.com/vi/{video_data['id']}/maxresdefault.jpg"

        # Post to Facebook with thumbnail
        success = facebook_poster.post(message, image_url=thumbnail_url)
        status = 'success' if success else 'failed'

        # Save posted content record
        if success:
            PostedContent.objects.update_or_create(
                content_type='live',
                youtube_id=video_data['id'],
                defaults={
                    'title': video_data['title'],
                    'url': video_data['url'],
                    'channel': channel,
                    'facebook_post_id': getattr(facebook_poster, 'last_post_id', ''),
                }
            )

        # Log
        self._log(
            log_type='live',
            status=status,
            title=video_data['title'],
            message=message,
            youtube_channel=channel,
            discord_logger=discord_logger
        )

    def _log(self, log_type, status, title, message, youtube_channel, discord_logger):
        """Create a NotificationLog entry and optionally send to Discord."""
        log_entry = NotificationLog.objects.create(
            log_type=log_type,
            status=status,
            title=title,
            message=message,
            youtube_channel=youtube_channel,
        )

        # Send to Discord
        if discord_logger:
            discord_msg = f"[{log_type.upper()}] {status.upper()}: {title}\n{message}"
            sent = discord_logger.log(discord_msg)
            log_entry.discord_sent = sent
            log_entry.save(update_fields=['discord_sent'])