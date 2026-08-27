"""
Views for the notifier app.
The main interface is the Django admin, but we provide a simple home page for quick status.
"""

from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from .models import GlobalSettings, YouTubeChannel, NotificationLog
from .monitor_runner import get_monitor, start_monitor_thread, stop_monitor_thread


def home(request):
    """
    Simple status page. Most configuration happens in the admin.
    """
    settings = GlobalSettings.get_settings()
    channels = YouTubeChannel.objects.filter(active=True)
    recent_logs = NotificationLog.objects.all()[:10]

    context = {
        'settings': settings,
        'channels': channels,
        'recent_logs': recent_logs,
    }
    return render(request, 'notifier_app/home.html', context)


@staff_member_required
@require_http_methods(["POST"])
def toggle_monitoring(request):
    """Toggle monitoring on/off via web."""
    settings = GlobalSettings.get_settings()
    settings.monitoring_enabled = not settings.monitoring_enabled
    settings.save()

    if settings.monitoring_enabled:
        start_monitor_thread()
    else:
        stop_monitor_thread()

    return JsonResponse({
        'monitoring_enabled': settings.monitoring_enabled,
        'message': f"Monitoring {'enabled' if settings.monitoring_enabled else 'disabled'}"
    })


@staff_member_required
@require_http_methods(["POST"])
def trigger_check(request):
    """Trigger an immediate check for new content."""
    monitor = get_monitor()
    if monitor:
        monitor.trigger_check_now()
        return JsonResponse({'message': 'Check triggered'})
    return JsonResponse({'message': 'Monitor not running'}, status=400)