"""
Database models for the notifier app.
All configuration is managed through the Django admin interface.
"""

from django.db import models
from django.core.validators import MinValueValidator


class GlobalSettings(models.Model):
    """
    Singleton model to hold global application settings.
    Only one instance of this model should exist.
    """
    youtube_api_key = models.CharField(
        max_length=255,
        blank=True,
        help_text="YouTube Data API v3 key (get from Google Cloud Console)"
    )
    youtube_poll_interval = models.IntegerField(
        default=18000,
        validators=[MinValueValidator(10)],
        help_text="How often (in seconds) to check for new videos/live streams (default: 18000 = 5 hours)"
    )
    facebook_page_id = models.CharField(
        max_length=255,
        blank=True,
        help_text="Your Facebook Page ID"
    )
    facebook_access_token = models.TextField(
        blank=True,
        help_text="Facebook Page Access Token (auto-refreshed if user token is set)"
    )
    facebook_api_version = models.CharField(
        max_length=20,
        default='v26.0',
        help_text="Facebook Graph API version to use"
    )
    facebook_app_id = models.CharField(
        max_length=50,
        blank=True,
        help_text="Facebook App ID (for token auto-refresh)"
    )
    facebook_app_secret = models.CharField(
        max_length=255,
        blank=True,
        help_text="Facebook App Secret (for token auto-refresh)"
    )
    facebook_user_access_token = models.TextField(
        blank=True,
        help_text="Long-lived User Access Token (for auto-refreshing page token)"
    )
    facebook_token_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the current page token expires (auto-updated)"
    )
    discord_webhook_url = models.URLField(
        blank=True,
        help_text="Discord webhook URL for sending log messages"
    )
    discord_username = models.CharField(
        max_length=100,
        default='Facebook Post Notifier',
        help_text="Username to display when sending Discord messages"
    )
    discord_avatar_url = models.URLField(
        blank=True,
        help_text="Optional avatar URL for Discord webhook messages"
    )
    monitoring_enabled = models.BooleanField(
        default=True,
        help_text="Whether the YouTube monitor is currently running"
    )

    class Meta:
        verbose_name = "Global Settings"
        verbose_name_plural = "Global Settings"

    def __str__(self):
        return "Global Settings"

    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        if not self.pk and GlobalSettings.objects.exists():
            existing = GlobalSettings.objects.first()
            self.pk = existing.pk
        super().save(*args, **kwargs)

    @classmethod
    def get_settings(cls):
        """Get the singleton settings instance, creating defaults if needed."""
        settings, _ = cls.objects.get_or_create(pk=1)
        return settings


class YouTubeChannel(models.Model):
    """
    Represents a YouTube channel to monitor.
    """
    name = models.CharField(
        max_length=255,
        help_text="Friendly name for this channel (for your reference)"
    )
    channel_id = models.CharField(
        max_length=255,
        unique=True,
        help_text="YouTube channel ID (starts with UC...)"
    )
    active = models.BooleanField(
        default=True,
        help_text="Whether to monitor this channel for new videos/live streams"
    )
    last_check_time = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last time this channel was checked for new videos"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = "YouTube Channel"
        verbose_name_plural = "YouTube Channels"

    def __str__(self):
        status = "" if self.active else " (paused)"
        return f"{self.name}{status}"


class PostPreset(models.Model):
    """
    Defines a preset format for Facebook posts.
    """
    EVENT_TYPE_CHOICES = [
        ('video', 'New Video'),
        ('live', 'Live Stream'),
    ]

    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Friendly name for this preset"
    )
    event_type = models.CharField(
        max_length=10,
        choices=EVENT_TYPE_CHOICES,
        default='video',
        help_text="When to use this preset"
    )
    template = models.TextField(
        help_text='Format template. Available placeholders: {title}, {url}, {channel}, {description}'
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this preset is currently in use"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['event_type', 'name']
        verbose_name = "Post Preset"
        verbose_name_plural = "Post Presets"

    def __str__(self):
        status = "" if self.is_active else " (inactive)"
        return f"{self.name} ({self.get_event_type_display()}){status}"

    def render(self, video_data: dict) -> str:
        """Render the template with video data."""
        return self.template.format(
            title=video_data.get('title', ''),
            url=video_data.get('url', ''),
            channel=video_data.get('channel_title', ''),
            description=video_data.get('description', '')
        )


class NotificationLog(models.Model):
    """
    Logs every notification sent (or attempted).
    """
    LOG_TYPE_CHOICES = [
        ('video', 'New Video'),
        ('live', 'Live Stream'),
        ('error', 'Error'),
        ('info', 'Info'),
    ]

    STATUS_CHOICES = [
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('skipped', 'Skipped'),
    ]

    log_type = models.CharField(max_length=10, choices=LOG_TYPE_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    title = models.CharField(max_length=500, blank=True)
    message = models.TextField()
    youtube_channel = models.ForeignKey(
        YouTubeChannel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logs'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    discord_sent = models.BooleanField(
        default=False,
        help_text="Whether this log was sent to Discord"
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Notification Log"
        verbose_name_plural = "Notification Logs"

    def __str__(self):
        return f"[{self.created_at.strftime('%Y-%m-%d %H:%M')}] {self.log_type}: {self.title[:50]}"


class ChannelCheckLog(models.Model):
    """
    Logs each monitoring cycle per channel — proves the system checked on schedule.
    """
    STATUS_CHOICES = [
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('skipped', 'Skipped'),
    ]

    youtube_channel = models.ForeignKey(
        YouTubeChannel,
        on_delete=models.CASCADE,
        related_name='check_logs'
    )
    check_time = models.DateTimeField(auto_now_add=True, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='success')
    videos_found = models.IntegerField(default=0)
    live_streams_found = models.IntegerField(default=0)
    error_message = models.TextField(blank=True, help_text="Optional error details")

    class Meta:
        ordering = ['-check_time']
        verbose_name = "Channel Check Log"
        verbose_name_plural = "Channel Check Logs"

    def __str__(self):
        return f"[{self.check_time.strftime('%Y-%m-%d %H:%M')}] {self.youtube_channel.name} — {self.status}"


class PostedContent(models.Model):
    """
    Tracks content that has already been posted to Facebook.
    Used to prevent duplicate posts.
    """
    CONTENT_TYPE_CHOICES = [
        ('video', 'Video'),
        ('live', 'Live Stream'),
    ]

    content_type = models.CharField(max_length=10, choices=CONTENT_TYPE_CHOICES)
    youtube_id = models.CharField(
        max_length=50,
        help_text="YouTube video ID"
    )
    title = models.CharField(max_length=500)
    url = models.URLField()
    channel = models.ForeignKey(
        YouTubeChannel,
        on_delete=models.CASCADE,
        related_name='posted_content'
    )
    facebook_post_id = models.CharField(
        max_length=255,
        blank=True,
        help_text="ID of the Facebook post (if successful)"
    )
    posted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-posted_at']
        verbose_name = "Posted Content"
        verbose_name_plural = "Posted Content"
        unique_together = [['content_type', 'youtube_id']]

    def __str__(self):
        return f"{self.content_type}: {self.title[:50]}"