"""
YouTube monitor module.
Reads configuration from the Django database instead of a config file.
"""

import time
import threading
import logging
from typing import Callable, Optional
from datetime import datetime, timezone, timedelta

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .models import GlobalSettings, YouTubeChannel, PostPreset, NotificationLog, PostedContent, ChannelCheckLog
try:
    from youtube_api.models import YouTubeAPIKey
except ImportError:
    YouTubeAPIKey = None

logger = logging.getLogger(__name__)

# YouTube Data API v3 quota costs (units per request)
QUOTA_COST_CHANNELS_LIST = 1
QUOTA_COST_PLAYLIST_ITEMS_LIST = 1
QUOTA_COST_SEARCH_LIST = 100  # แพงมาก!
QUOTA_COST_THRESHOLD = 0.8  # rotate เมื่อใช้ > 80%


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
        self._last_token_check = None  # Track last token check time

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

    def _try_rotate_key(self, error=None):
        """Rotate to next API key with lowest quota usage."""
        if not YouTubeAPIKey:
            return False

        current_key = GlobalSettings.get_settings().youtube_api_key
        try:
            # Find key with lowest quota usage (not current)
            next_key = YouTubeAPIKey.objects.exclude(
                key=current_key
            ).order_by('quota_used_today', 'created_at').first()

            if next_key:
                # Mark current key as inactive
                YouTubeAPIKey.objects.filter(key=current_key).update(is_use=False)
                # Activate next key
                next_key.rotate_in()
                GlobalSettings.get_settings().youtube_api_key = next_key.key
                GlobalSettings.get_settings().save()
                # Reset client
                self._youtube = None
                self._current_key = None
                reason = "429 error" if error else "quota low"
                logger.info(f"Rotated key: {current_key[:10]}... -> {next_key.key[:10]}... ({reason})")
                return True
            else:
                logger.error("No more API keys available")
                return False
        except Exception as e:
            logger.error(f"Rotation error: {e}")
            return False

    def _check_quota_and_rotate(self):
        """Proactively rotate if current key quota is low."""
        if not YouTubeAPIKey:
            return

        current_key_str = GlobalSettings.get_settings().youtube_api_key
        try:
            current_key_obj = YouTubeAPIKey.objects.get(key=current_key_str)
            if current_key_obj.is_quota_low(QUOTA_COST_THRESHOLD):
                logger.warning(f"Key quota low: {current_key_obj.quota_percent_used:.0f}%, rotating...")
                self._try_rotate_key()
        except YouTubeAPIKey.DoesNotExist:
            pass

    def _track_quota(self, units):
        """Track quota usage for current key."""
        if not YouTubeAPIKey:
            return
        try:
            key_obj = YouTubeAPIKey.objects.get(key=GlobalSettings.get_settings().youtube_api_key)
            key_obj.increment_quota(units)
        except YouTubeAPIKey.DoesNotExist:
            pass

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

    def _check_and_refresh_facebook_token(self, facebook_poster, discord_logger, settings):
        """
        Check Facebook token expiry and refresh if needed.
        Returns True if token is valid, False if expired and can't refresh.
        """
        # Only check once per hour to avoid excessive API calls
        now = datetime.now(timezone.utc)
        if self._last_token_check and (now - self._last_token_check).total_seconds() < 3600:
            return facebook_poster.access_token is not None

        self._last_token_check = now

        try:
            status = facebook_poster.check_token_expiry()

            if status['is_valid'] and not status['needs_refresh']:
                logger.debug(f"Facebook token valid, {status['days_remaining']} days remaining")
                return True

            # Token needs refresh
            if not facebook_poster.user_access_token:
                logger.warning("Facebook token expired but no user access token for auto-refresh")
                if discord_logger:
                    discord_logger.log_embed(
                        log_type='error',
                        status='failed',
                        title='Facebook Token Expired',
                        message=(
                            'The Facebook Page Access Token has expired and cannot be auto-refreshed.\n'
                            'Please configure a Long-lived User Access Token in Global Settings.'
                        ),
                        youtube_channel_name='System',
                        extra_fields=[{
                            'name': '\u26a0\ufe0f Action Required',
                            'value': 'Go to Admin > Global Settings > Facebook Token Auto-Refresh',
                            'inline': False,
                        }],
                    )
                return False

            # Attempt auto-refresh
            logger.info("Facebook token expired or about to expire, attempting auto-refresh...")
            success = facebook_poster.refresh_page_token(settings)

            if success:
                logger.info("Facebook token refreshed successfully")
                if discord_logger:
                    discord_logger.log_embed(
                        log_type='info',
                        status='success',
                        title='Facebook Token Auto-Refreshed',
                        message='The Facebook Page Access Token was automatically refreshed.',
                        youtube_channel_name='System',
                    )
                return True
            else:
                logger.error(f"Facebook token refresh failed: {facebook_poster.last_error}")
                if discord_logger:
                    discord_logger.log_embed(
                        log_type='error',
                        status='failed',
                        title='Facebook Token Refresh Failed',
                        message=f'Failed to auto-refresh the Facebook token:\n{facebook_poster.last_error}',
                        youtube_channel_name='System',
                    )
                return False

        except Exception as e:
            logger.error(f"Error checking Facebook token: {e}")
            return facebook_poster.access_token is not None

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

                # Check and refresh Facebook token if needed
                self._check_and_refresh_facebook_token(facebook_poster, discord_logger, settings)

                # Check each active channel
                channels = YouTubeChannel.objects.filter(active=True)
                for i, channel in enumerate(channels):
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
                    # Delay 5s between channels to avoid burst API calls
                    if i < len(channels) - 1:
                        self._wait(self._stop_event, timeout=5)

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
        # Check quota before starting
        self._check_quota_and_rotate()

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
            self._track_quota(QUOTA_COST_CHANNELS_LIST)
        except HttpError as e:
            if e.resp.status == 429:
                logger.warning(f"429 for {channel.name}, rotating...")
                if self._try_rotate_key(e):
                    try:
                        youtube = self._get_youtube_client()
                        channel_response = youtube.channels().list(
                            part='contentDetails',
                            id=channel.channel_id
                        ).execute()
                        self._track_quota(QUOTA_COST_CHANNELS_LIST)
                    except HttpError as e2:
                        logger.error(f"Error after rotation: {e2}")
                        return
                else:
                    logger.error(f"No keys left for {channel.name}")
                    return
            else:
                logger.error(f"YouTube error for {channel.name}: {e}")
                return

        if not channel_response.get('items'):
            logger.warning(f"No channel found: {channel.channel_id}")
            return

        uploads_playlist_id = channel_response['items'][0]['contentDetails']['relatedPlaylists']['uploads']

        # Check for new videos
        try:
            playlist_response = youtube.playlistItems().list(
                part='snippet',
                playlistId=uploads_playlist_id,
                maxResults=5
            ).execute()
            self._track_quota(QUOTA_COST_PLAYLIST_ITEMS_LIST)
        except HttpError as e:
            logger.error(f"Playlist error: {e}")
            return

        # Get the last check time for this channel (from DB or default to start of today)
        last_check = channel.last_check_time
        if last_check is None:
            # Default: start of today 00:15 Thai time (UTC+7) = 17:15 UTC previous day
            now_utc = datetime.now(timezone.utc)
            if now_utc.hour > 17 or (now_utc.hour == 17 and now_utc.minute >= 15):
                # Past 17:15 UTC = past 00:15 Thai, use today's 17:15 UTC
                last_check = now_utc.replace(hour=17, minute=15, second=0, microsecond=0)
            else:
                # Before 17:15 UTC = before 00:15 Thai, use yesterday's 17:15 UTC
                from datetime import timedelta
                last_check = (now_utc - timedelta(days=1)).replace(hour=17, minute=15, second=0, microsecond=0)

        for item in playlist_response.get('items', []):
            snippet = item['snippet']
            published_at = datetime.strptime(snippet['publishedAt'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)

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
            published_at = datetime.strptime(snippet['publishedAt'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
            if published_at > last_check:
                videos_found += 1

        # Update last check time in DB
        channel.last_check_time = datetime.now(timezone.utc)
        channel.save(update_fields=['last_check_time'])

        # Check for active live streams (skip if quota low - saves 100 units/channel)
        live_found = 0
        skip_live = False
        try:
            key_obj = YouTubeAPIKey.objects.get(key=GlobalSettings.get_settings().youtube_api_key)
            if key_obj.is_quota_low(0.7):  # skip if >70% used
                skip_live = True
                logger.info(f"Skipping live search for {channel.name} (quota: {key_obj.quota_percent_used:.0f}%)")
        except Exception:
            pass

        if not skip_live:
            try:
                search_response = youtube.search().list(
                    part='snippet',
                    channelId=channel.channel_id,
                    eventType='live',
                    type='video'
                ).execute()
                self._track_quota(QUOTA_COST_SEARCH_LIST)
            except HttpError as e:
                if e.resp.status == 429:
                    logger.warning(f"429 on live search, rotating...")
                    if self._try_rotate_key(e):
                        try:
                            youtube = self._get_youtube_client()
                            search_response = youtube.search().list(
                                part='snippet',
                                channelId=channel.channel_id,
                                eventType='live',
                                type='video'
                            ).execute()
                            self._track_quota(QUOTA_COST_SEARCH_LIST)
                        except HttpError as e2:
                            logger.error(f"Live search error after rotation: {e2}")
                            return
                    else:
                        logger.error("No keys left for live search")
                        return
                else:
                    logger.error(f"Live search error: {e}")
                    return

            for item in search_response.get('items', []):
                snippet = item['snippet']
                video_id = item['id']['videoId']
                live_found += 1
                video_data = {
                    'id': video_id,
                    'title': snippet['title'],
                    'description': snippet['description'],
                    'published_at': datetime.strptime(snippet['publishedAt'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc),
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
        # Check if already posted to Facebook
        if PostedContent.objects.filter(content_type='video', youtube_id=video_data['id']).exists():
            logger.debug(f"Already posted video: {video_data['title']}")
            return

        # Check if already notified (even if FB post failed)
        if NotificationLog.objects.filter(
            log_type='video',
            title=video_data['title'],
            youtube_channel=channel
        ).exclude(status='failed').exists():
            logger.debug(f"Already notified video: {video_data['title']}")
            return

        # Get the active preset for videos
        preset = PostPreset.objects.filter(event_type='video', is_active=True).first()
        if not preset:
            logger.warning("No active video preset found. Skipping post.")
            self._log('video', 'skipped', video_data['title'],
                     "No active video preset configured.", channel, discord_logger,
                     video_data=video_data)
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

        # Build error message for Discord embed (kept separate from log message)
        fb_error = facebook_poster.last_error if not success and facebook_poster.last_error else None

        self._log(
            log_type='video',
            status=status,
            title=video_data['title'],
            message=message,
            youtube_channel=channel,
            discord_logger=discord_logger,
            video_data=video_data,
            error_message=fb_error,
        )

    def _handle_new_live_stream(self, video_data: dict, channel: YouTubeChannel, facebook_poster, discord_logger):
        """Handle a new live stream."""
        # Check if already posted to Facebook
        if PostedContent.objects.filter(content_type='live', youtube_id=video_data['id']).exists():
            logger.debug(f"Already posted live stream: {video_data['title']}")
            return

        # Check if already notified (even if FB post failed)
        if NotificationLog.objects.filter(
            log_type='live',
            title=video_data['title'],
            youtube_channel=channel
        ).exclude(status='failed').exists():
            logger.debug(f"Already notified live stream: {video_data['title']}")
            return

        preset = PostPreset.objects.filter(event_type='live', is_active=True).first()
        if not preset:
            logger.warning("No active live stream preset found. Skipping post.")
            self._log('live', 'skipped', video_data['title'],
                     "No active live stream preset configured.", channel, discord_logger,
                     video_data=video_data)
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

        # Build error message for Discord embed (kept separate from log message)
        fb_error = facebook_poster.last_error if not success and facebook_poster.last_error else None

        self._log(
            log_type='live',
            status=status,
            title=video_data['title'],
            message=message,
            youtube_channel=channel,
            discord_logger=discord_logger,
            video_data=video_data,
            error_message=fb_error,
        )

    def _log(self, log_type, status, title, message, youtube_channel, discord_logger, video_data=None, error_message=None):
        """Create a NotificationLog entry and optionally send a rich embed to Discord."""
        # Store clean message in DB (error goes to Discord embed only)
        log_entry = NotificationLog.objects.create(
            log_type=log_type,
            status=status,
            title=title,
            message=message,
            youtube_channel=youtube_channel,
        )

        # Send to Discord with rich embed
        if discord_logger:
            # Extract structured data from video_data if available
            video_url = ''
            thumbnail_url = ''
            published_at = None
            channel_name = youtube_channel.name if youtube_channel else ''

            if video_data:
                video_url = video_data.get('url', '')
                published_at = video_data.get('published_at')
                video_id = video_data.get('id', '')
                if video_id:
                    thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"

            # Build extra fields for error display
            extra_fields = []
            if error_message:
                extra_fields.append({
                    'name': '\u274c Error',
                    'value': error_message[:1024],  # Discord field value limit
                    'inline': False,
                })

            sent = discord_logger.log_embed(
                log_type=log_type,
                status=status,
                title=title,
                message=message,
                youtube_channel_name=channel_name,
                video_url=video_url,
                thumbnail_url=thumbnail_url,
                published_at=published_at,
                extra_fields=extra_fields or None,
            )
            log_entry.discord_sent = sent
            log_entry.save(update_fields=['discord_sent'])
