"""
Django admin configuration for notifier_app.
All configuration is managed through the Django admin interface.
"""

from django.contrib import admin
from django.urls import path
from django.shortcuts import redirect
from django.utils.html import format_html
from .models import GlobalSettings, YouTubeChannel, PostPreset, NotificationLog, PostedContent, ChannelCheckLog
from .monitor_runner import get_monitor, start_monitor_thread, stop_monitor_thread


@admin.register(GlobalSettings)
class GlobalSettingsAdmin(admin.ModelAdmin):
    """Singleton admin for global settings."""

    def has_add_permission(self, request):
        # Prevent adding new instances
        return not GlobalSettings.objects.exists()

    def changelist_view(self, request, extra_context=None):
        # Redirect to the only settings instance or to add one
        settings = GlobalSettings.get_settings()
        return redirect('admin:notifier_app_globalsettings_change', settings.pk)

    fieldsets = (
        ('YouTube Settings', {
            'fields': ('youtube_api_key', 'youtube_poll_interval'),
            'description': 'Settings for the YouTube Data API integration.'
        }),
        ('Facebook Settings', {
            'fields': ('facebook_page_id', 'facebook_access_token', 'facebook_api_version'),
            'description': 'Settings for posting to your Facebook Page.'
        }),
        ('Discord Settings', {
            'fields': ('discord_webhook_url', 'discord_username', 'discord_avatar_url'),
            'description': 'Settings for logging to Discord via webhook.'
        }),
        ('Monitor Control', {
            'fields': ('monitoring_enabled',),
            'description': 'Enable or disable the background monitor. The monitor checks for new content based on the poll interval.'
        }),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Restart monitor if settings changed
        monitor = get_monitor()
        if monitor:
            monitor.reload_settings()


@admin.register(YouTubeChannel)
class YouTubeChannelAdmin(admin.ModelAdmin):
    list_display = ('name', 'channel_id', 'active', 'created_at')
    list_filter = ('active', 'created_at')
    search_fields = ('name', 'channel_id')
    list_editable = ('active',)
    actions = ['enable_channels', 'disable_channels']

    def enable_channels(self, request, queryset):
        updated = queryset.update(active=True)
        self.message_user(request, f"{updated} channel(s) enabled.")
    enable_channels.short_description = "Enable selected channels"

    def disable_channels(self, request, queryset):
        updated = queryset.update(active=False)
        self.message_user(request, f"{updated} channel(s) disabled.")
    disable_channels.short_description = "Disable selected channels"


@admin.register(PostPreset)
class PostPresetAdmin(admin.ModelAdmin):
    list_display = ('name', 'event_type', 'is_active', 'updated_at')
    list_filter = ('event_type', 'is_active')
    search_fields = ('name', 'template')
    list_editable = ('is_active',)
    fieldsets = (
        (None, {
            'fields': ('name', 'event_type', 'is_active')
        }),
        ('Template', {
            'fields': ('template',),
            'description': 'Available placeholders: {title}, {url}, {channel}, {description}'
        }),
    )


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'log_type', 'status', 'title', 'youtube_channel', 'discord_sent')
    list_filter = ('log_type', 'status', 'discord_sent', 'created_at')
    search_fields = ('title', 'message')
    readonly_fields = ('created_at', 'log_type', 'status', 'title', 'message', 'youtube_channel', 'discord_sent')
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False


@admin.register(PostedContent)
class PostedContentAdmin(admin.ModelAdmin):
    list_display = ('posted_at', 'content_type', 'title', 'channel', 'facebook_post_id')
    list_filter = ('content_type', 'channel', 'posted_at')
    search_fields = ('title', 'youtube_id', 'facebook_post_id')
    readonly_fields = ('content_type', 'youtube_id', 'title', 'url', 'channel',
                      'facebook_post_id', 'posted_at')
    date_hierarchy = 'posted_at'

    def has_add_permission(self, request):
        return False


@admin.register(ChannelCheckLog)
class ChannelCheckLogAdmin(admin.ModelAdmin):
    list_display = ('check_time', 'youtube_channel', 'status', 'videos_found', 'live_streams_found')
    list_filter = ('status', 'check_time', 'youtube_channel')
    search_fields = ('youtube_channel__name',)
    readonly_fields = ('check_time', 'status', 'videos_found', 'live_streams_found', 'error_message')
    date_hierarchy = 'check_time'

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# Customize admin site header
admin.site.site_header = "YouTube Notifier Administration"
admin.site.site_title = "YouTube Notifier Admin"
admin.site.index_title = "Welcome to YouTube Notifier"