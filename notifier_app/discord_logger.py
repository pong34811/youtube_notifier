"""
Discord logger for sending messages via webhook.
Reads webhook URL from the GlobalSettings model.
"""

import logging
import requests

logger = logging.getLogger(__name__)


class DiscordLogger:
    """Sends log messages to Discord via webhook."""

    def __init__(self, settings_obj):
        self.webhook_url = settings_obj.discord_webhook_url
        self.username = settings_obj.discord_username or 'Facebook Post Notifier'
        self.avatar_url = settings_obj.discord_avatar_url

    def log(self, message: str) -> bool:
        """Send a log message to Discord. Returns True if successful."""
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

        try:
            response = requests.post(self.webhook_url, json=payload, timeout=15)
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Error sending to Discord: {e}")
            return False