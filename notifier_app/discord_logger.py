"""
Discord logger for sending messages via webhook.
Reads webhook URL from the GlobalSettings model.
Supports both plain text and rich embed formats.
"""

import logging
from datetime import datetime, timezone

import requests

logger = logging.getLogger(__name__)

# Color codes for embeds (decimal values)
COLOR_SUCCESS = 0x2ECC71   # Green
COLOR_FAILED = 0xE74C3C    # Red
COLOR_SKIPPED = 0xF39C12   # Orange/Amber
COLOR_INFO = 0x3498DB      # Blue
COLOR_LIVE = 0xFF0000      # Red for live streams
COLOR_ERROR = 0xE74C3C     # Red

LOG_TYPE_CONFIG = {
    'video': {
        'icon': '\U0001f3ac',
        'label': 'Video',
        'color': COLOR_SUCCESS,
    },
    'live': {
        'icon': '\U0001f534',
        'label': 'Live Stream',
        'color': COLOR_LIVE,
    },
    'error': {
        'icon': '\u274c',
        'label': 'Error',
        'color': COLOR_ERROR,
    },
    'info': {
        'icon': '\u2139\ufe0f',
        'label': 'Info',
        'color': COLOR_INFO,
    },
}

STATUS_EMOJI = {
    'success': '\u2705',
    'failed': '\u274c',
    'skipped': '\u23ed\ufe0f',
}


class DiscordLogger:
    """Sends log messages to Discord via webhook using rich embeds."""

    def __init__(self, settings_obj):
        self.webhook_url = settings_obj.discord_webhook_url
        self.username = settings_obj.discord_username or 'Facebook Post Notifier'
        self.avatar_url = settings_obj.discord_avatar_url

    def log(self, message: str) -> bool:
        """Send a plain text log message to Discord. Returns True if successful."""
        if not self.webhook_url:
            logger.debug("Discord webhook URL not configured; skipping")
            return False

        # Discord messages have a 2000 character limit
        if len(message) > 1900:
            message = message[:1900] + "... (truncated)"

        payload = {
            'content': message,
            'username': self.username
        }
        if self.avatar_url:
            payload['avatar_url'] = self.avatar_url

        return self._send(payload)

    def log_embed(
        self,
        log_type: str,
        status: str,
        title: str,
        message: str,
        youtube_channel_name: str = '',
        video_url: str = '',
        thumbnail_url: str = '',
        published_at=None,
        extra_fields=None,
    ) -> bool:
        """
        Send a rich embed notification to Discord.

        Args:
            log_type: 'video', 'live', 'error', or 'info'
            status: 'success', 'failed', or 'skipped'
            title: Main title of the notification
            message: Description / body text
            youtube_channel_name: Name of the YouTube channel
            video_url: Direct link to the YouTube video
            thumbnail_url: Thumbnail image URL
            published_at: When the video was published (datetime)
            extra_fields: List of {"name": ..., "value": ..., "inline": ...} dicts
        """
        if not self.webhook_url:
            logger.debug("Discord webhook URL not configured; skipping")
            return False

        config = LOG_TYPE_CONFIG.get(log_type, LOG_TYPE_CONFIG['info'])
        status_emoji = STATUS_EMOJI.get(status, '\u2753')

        # Build embed color based on log type and status
        if status == 'failed':
            color = COLOR_FAILED
        elif status == 'skipped':
            color = COLOR_SKIPPED
        else:
            color = config.get('color', COLOR_INFO)

        # Build embed title
        embed_title = f"{config['icon']} {status_emoji} {config['label']} \u2014 {status.upper()}"

        # Build embed description
        description_parts = [f"**{title}**"]
        if message and message != title:
            description_parts.append(message)

        # Build fields
        fields = []
        if youtube_channel_name:
            fields.append({
                'name': '\U0001f4fa Channel',
                'value': youtube_channel_name,
                'inline': True,
            })
        if video_url:
            fields.append({
                'name': '\U0001f517 Link',
                'value': f"[Watch on YouTube]({video_url})",
                'inline': True,
            })
        if extra_fields:
            fields.extend(extra_fields)

        # Build timestamp
        timestamp = published_at.isoformat() if published_at else datetime.now(timezone.utc).isoformat()

        # Build embed object
        embed = {
            'title': embed_title,
            'description': '\n'.join(description_parts),
            'color': color,
            'fields': fields,
            'footer': {
                'text': 'YouTube \u2192 Facebook Notifier',
            },
            'timestamp': timestamp,
        }

        # Add thumbnail if available
        if thumbnail_url:
            embed['thumbnail'] = {'url': thumbnail_url}

        # Build payload
        payload = {
            'username': self.username,
            'embeds': [embed],
        }
        if self.avatar_url:
            payload['avatar_url'] = self.avatar_url

        # Fallback: if embed fails, try plain text
        success = self._send(payload)
        if not success:
            logger.warning("Embed send failed, falling back to plain text")
            fallback_msg = f"[{log_type.upper()}] {status.upper()}: {title}\n{message}"
            if video_url:
                fallback_msg += f"\n{video_url}"
            return self.log(fallback_msg)
        return True

    def _send(self, payload: dict) -> bool:
        """Send payload to Discord webhook. Returns True if successful."""
        try:
            response = requests.post(self.webhook_url, json=payload, timeout=15)
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Error sending to Discord: {e}")
            return False
