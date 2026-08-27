"""
Monitor runner module.
Manages the lifecycle of the YouTube monitor thread.
"""

import logging
import threading

logger = logging.getLogger(__name__)

# Module-level singleton
_monitor = None
_lock = threading.Lock()


def get_monitor():
    """Get the global monitor instance (creating it if needed)."""
    global _monitor
    with _lock:
        if _monitor is None:
            from .monitor import YouTubeMonitor
            _monitor = YouTubeMonitor()
    return _monitor


def start_monitor_thread():
    """Start the monitor thread if monitoring is enabled in settings."""
    from .models import GlobalSettings
    settings = GlobalSettings.get_settings()
    if not settings.monitoring_enabled:
        logger.info("Monitoring is disabled in settings; not starting thread")
        return

    monitor = get_monitor()
    monitor.start()


def stop_monitor_thread():
    """Stop the monitor thread."""
    monitor = get_monitor()
    monitor.stop()