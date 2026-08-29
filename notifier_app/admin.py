"""
Django admin configuration for notifier_app.
All configuration is managed through the Django admin interface.
"""

from django.contrib import admin, messages
from django.urls import path
from django.shortcuts import redirect
from django.utils.html import format_html
from .models import GlobalSettings, YouTubeChannel, PostPreset, NotificationLog, PostedContent, ChannelCheckLog
from .monitor_runner import get_monitor, start_monitor_thread, stop_monitor_thread


@admin.register(GlobalSettings)
class GlobalSettingsAdmin(admin.ModelAdmin):
    """Singleton admin for global settings."""
    change_form_template = 'admin/globalsettings_change_form.html'

    def has_add_permission(self, request):
        # Prevent adding new instances
        return not GlobalSettings.objects.exists()

    def changelist_view(self, request, extra_context=None):
        # Redirect to the only settings instance or to add one
        settings = GlobalSettings.get_settings()
        return redirect('admin:notifier_app_globalsettings_change', settings.pk)

    def get_urls(self):
        custom_urls = [
            path(
                'test-discord-webhook/',
                self.admin_site.admin_view(self.test_discord_webhook_view),
                name='globalsettings_test_discord_webhook',
            ),
        ]
        return custom_urls + super().get_urls()

    def test_discord_webhook_view(self, request):
        """Send a test embed to the configured Discord webhook."""
        from datetime import datetime, timezone
        from .discord_logger import DiscordLogger

        settings_obj = GlobalSettings.get_settings()

        if not settings_obj.discord_webhook_url:
            messages.error(request, "❌ Discord webhook URL is not configured. Please save a webhook URL first.")
            return redirect('admin:notifier_app_globalsettings_change', settings_obj.pk)

        discord_logger = DiscordLogger(settings_obj)
        now = datetime.now(timezone.utc)

        sent = discord_logger.log_embed(
            log_type='info',
            status='success',
            title='Test Webhook',
            message='This is a test message from YouTube Notifier admin.\nIf you can see this embed, your Discord webhook is working correctly! 🎉',
            youtube_channel_name='YouTube Notifier',
            video_url='',
            thumbnail_url='',
            published_at=now,
            extra_fields=[
                {
                    'name': '\U0001f916 Sent by',
                    'value': f'{request.user.username}',
                    'inline': True,
                },
                {
                    'name': '\U0001f4f1 Webhook',
                    'value': f'{settings_obj.discord_webhook_url[:40]}...',
                    'inline': True,
                },
            ],
        )

        if sent:
            messages.success(request, "✅ Test Discord embed sent successfully! Check your Discord channel.")
        else:
            messages.error(request, "❌ Failed to send test embed. Please check your webhook URL and try again.")

        return redirect('admin:notifier_app_globalsettings_change', settings_obj.pk)

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        extra_context = extra_context or {}
        # Check if there's a query param indicating test result
        if request.GET.get('test_sent') == '1':
            extra_context['test_webhook_result'] = '✅ Test embed sent!'
            extra_context['test_webhook_success'] = True
        elif request.GET.get('test_sent') == '0':
            extra_context['test_webhook_result'] = '❌ Failed to send test embed'
            extra_context['test_webhook_success'] = False
        return super().changeform_view(request, object_id, form_url, extra_context)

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
            'description': 'Settings for logging to Discord via webhook. Use the button below to test your webhook.'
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
    list_display = ('created_at', 'log_type', 'status', 'title', 'youtube_channel', 'posted_to_fb', 'discord_sent')
    list_filter = ('log_type', 'status', 'discord_sent', 'created_at')
    search_fields = ('title', 'message')
    readonly_fields = ('created_at', 'log_type', 'status', 'title', 'message', 'youtube_channel', 'discord_sent')
    date_hierarchy = 'created_at'
    actions = ['post_to_facebook']

    def has_add_permission(self, request):
        return False

    def posted_to_fb(self, obj):
        """Check if this video has been posted to Facebook."""
        import re
        url_match = re.search(r'https://www\.youtube\.com/watch\?v=(\S+)', obj.message or '')
        if not url_match:
            return '-'
        video_id = url_match.group(1)
        if PostedContent.objects.filter(youtube_id=video_id).exists():
            return '✅'
        return '❌'
    posted_to_fb.short_description = 'FB Posted'

    def post_to_facebook(self, request, queryset):
        """Post selected videos to Facebook."""
        from .facebook_poster import FacebookPoster
        from .models import PostPreset, PostedContent, GlobalSettings

        settings = GlobalSettings.get_settings()
        poster = FacebookPoster(settings)
        preset = PostPreset.objects.filter(event_type='video', is_active=True).first()

        if not preset:
            self.message_user(request, "No active video preset found!", level='error')
            return

        posted_count = 0
        for log in queryset:
            if log.log_type not in ('video', 'live'):
                continue

            import re
            url_match = re.search(r'https://www\.youtube\.com/watch\?v=(\S+)', log.message or '')
            if not url_match:
                continue

            video_id = url_match.group(1)
            if PostedContent.objects.filter(youtube_id=video_id).exists():
                self.message_user(request, f"Already posted: {log.title[:30]}")
                continue

            video_data = {
                'id': video_id,
                'title': log.title,
                'description': '',
                'channel_id': log.youtube_channel.channel_id if log.youtube_channel else '',
                'channel_name': log.youtube_channel.name if log.youtube_channel else '',
                'url': f'https://www.youtube.com/watch?v={video_id}'
            }

            message = preset.render(video_data)
            thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
            success = poster.post(message, image_url=thumbnail_url)

            if success:
                PostedContent.objects.update_or_create(
                    content_type=log.log_type,
                    youtube_id=video_id,
                    defaults={
                        'title': log.title,
                        'url': video_data['url'],
                        'channel': log.youtube_channel,
                        'facebook_post_id': poster.last_post_id,
                    }
                )
                posted_count += 1
                self.message_user(request, f"Posted: {log.title[:30]}")
            else:
                self.message_user(request, f"Failed to post: {log.title[:30]}", level='error')

        if posted_count:
            self.message_user(request, f"Successfully posted {posted_count} video(s) to Facebook")

    post_to_facebook.short_description = "Post selected videos to Facebook"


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
    actions = ['post_to_facebook']

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def post_to_facebook(self, request, queryset):
        """Post selected videos to Facebook."""
        from .facebook_poster import FacebookPoster
        from .models import PostPreset, PostedContent, NotificationLog, GlobalSettings

        settings = GlobalSettings.get_settings()
        poster = FacebookPoster(settings)
        preset = PostPreset.objects.filter(event_type='video', is_active=True).first()

        if not preset:
            self.message_user(request, "No active video preset found!", level='error')
            return

        posted_count = 0
        for log in queryset:
            if log.log_type not in ('video', 'live'):
                continue
            if PostedContent.objects.filter(youtube_id__in=[]).exists():
                continue

            # Extract video URL from message
            import re
            url_match = re.search(r'https://www\.youtube\.com/watch\?v=(\S+)', log.message or '')
            if not url_match:
                continue

            video_id = url_match.group(1)
            if PostedContent.objects.filter(youtube_id=video_id).exists():
                self.message_user(request, f"Already posted: {log.title[:30]}")
                continue

            video_data = {
                'id': video_id,
                'title': log.title,
                'description': '',
                'channel_id': log.youtube_channel.channel_id if log.youtube_channel else '',
                'channel_name': log.youtube_channel.name if log.youtube_channel else '',
                'url': f'https://www.youtube.com/watch?v={video_id}'
            }

            message = preset.render(video_data)
            thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
            success = poster.post(message, image_url=thumbnail_url)

            if success:
                PostedContent.objects.update_or_create(
                    content_type=log.log_type,
                    youtube_id=video_id,
                    defaults={
                        'title': log.title,
                        'url': video_data['url'],
                        'channel': log.youtube_channel,
                        'facebook_post_id': poster.last_post_id,
                    }
                )
                posted_count += 1
                self.message_user(request, f"Posted: {log.title[:30]}")
            else:
                self.message_user(request, f"Failed to post: {log.title[:30]}", level='error')

        if posted_count:
            self.message_user(request, f"Successfully posted {posted_count} video(s) to Facebook")

    post_to_facebook.short_description = "Post selected videos to Facebook"


# Customize admin site header
admin.site.site_header = "YouTube Notifier Administration"
admin.site.site_title = "YouTube Notifier Admin"
admin.site.index_title = "Welcome to YouTube Notifier"