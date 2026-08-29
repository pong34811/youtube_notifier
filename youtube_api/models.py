"""
YouTube API Keys management models.
Supports multiple API keys with automatic rotation to avoid rate limits.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
import logging

logger = logging.getLogger(__name__)


class YouTubeAPIKey(models.Model):
    """
    Stores a YouTube Data API v3 key.
    The system rotates between keys when quota is exceeded.
    """
    key = models.CharField(
        max_length=255,
        unique=True,
        help_text="YouTube Data API v3 key (get from Google Cloud Console)"
    )
    name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Friendly name for this key (optional)"
    )
    daily_quota = models.IntegerField(
        default=10000,
        validators=[MinValueValidator(1), MaxValueValidator(1000000)],
        help_text="Daily quota limit for this key (default: 10000)"
    )
    quota_used_today = models.IntegerField(
        default=0,
        help_text="Quota usage counter (reset daily)"
    )
    is_use = models.BooleanField(
        default=True,
        help_text="Whether this key is eligible for rotation"
    )
    last_used_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time this key was used in an API call"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "YouTube API Key"
        verbose_name_plural = "YouTube API Keys"

    def __str__(self):
        display_name = self.name or self.key[:20]
        status = "✓" if self.is_use else "✗"
        return f"{status} {display_name}"

    def rotate_in(self):
        """Mark this key as active and reset daily quota counter."""
        self.is_use = True
        self.quota_used_today = 0
        self.save(update_fields=['is_use', 'quota_used_today'])

    def rotate_out(self, reason=""):
        """Mark this key as inactive and log the reason."""
        self.is_use = False
        if reason:
            logger.warning(f"API key rotated out: {reason}")
        self.save(update_fields=['is_use'])

    def increment_quota(self, units=1):
        """Increment quota usage counter."""
        self.quota_used_today += units
        self.last_used_at = None  # will be set by caller
        self.save(update_fields=['quota_used_today'])

    @property
    def quota_remaining(self):
        """Remaining quota for today."""
        return max(0, self.daily_quota - self.quota_used_today)

    @property
    def quota_percent_used(self):
        """Percentage of quota used."""
        if self.daily_quota == 0:
            return 100
        return (self.quota_used_today / self.daily_quota) * 100

    def is_quota_low(self, threshold=0.8):
        """Check if quota is below threshold (default 80%)."""
        return self.quota_percent_used >= (threshold * 100)
