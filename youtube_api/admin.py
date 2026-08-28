"""
Django admin configuration for youtube_api app.
"""
from django.contrib import admin
from .models import YouTubeAPIKey


@admin.register(YouTubeAPIKey)
class YouTubeAPIKeyAdmin(admin.ModelAdmin):
    list_display = ('key_display', 'name', 'is_use', 'daily_quota', 'quota_used_today', 'last_used_at', 'created_at')
    list_filter = ('is_use', 'created_at')
    search_fields = ('key', 'name')
    readonly_fields = ('last_used_at', 'created_at')
    list_editable = ('is_use',)
    actions = ['activate_keys', 'deactivate_keys', 'reset_daily_quota']

    def key_display(self, obj):
        """Display a masked version of the API key."""
        if len(obj.key) <= 10:
            return obj.key
        return obj.key[:6] + '...' + obj.key[-4:]
    key_display.short_description = "API Key"

    def activate_keys(self, request, queryset):
        """Activate selected API keys."""
        updated = queryset.update(is_use=True)
        self.message_user(request, f"{updated} API key(s) activated.")
    activate_keys.short_description = "Activate selected keys"

    def deactivate_keys(self, request, queryset):
        """Deactivate selected API keys."""
        updated = queryset.update(is_use=False)
        self.message_user(request, f"{updated} API key(s) deactivated.")
    deactivate_keys.short_description = "Deactivate selected keys"

    def reset_daily_quota(self, request, queryset):
        """Reset daily quota counter for selected keys."""
        updated = queryset.update(quota_used_today=0)
        self.message_user(request, f"{updated} API key(s) quota reset.")
    reset_daily_quota.short_description = "Reset daily quota"

    fieldsets = (
        ('API Key Details', {
            'fields': ('key', 'name', 'daily_quota')
        }),
        ('Status', {
            'fields': ('is_use', 'quota_used_today', 'last_used_at')
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
