from django.apps import AppConfig


class NotifierAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'notifier_app'

    def ready(self):
        """
        Start the YouTube monitor in a background thread when Django starts.
        """
        import os
        from django.conf import settings
        # Avoid running twice in runserver (which calls ready twice)
        if os.environ.get('RUN_MAIN') != 'true' and not settings.DEBUG:
            return

        # Only run if not in management commands like migrate, makemigrations
        import sys
        if len(sys.argv) > 1 and sys.argv[1] in ['migrate', 'makemigrations', 'collectstatic', 'createsuperuser', 'shell']:
            return

        from .monitor_runner import start_monitor_thread
        start_monitor_thread()