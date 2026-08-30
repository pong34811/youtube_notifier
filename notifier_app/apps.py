from django.apps import AppConfig


class NotifierAppConfig(AppConfig):
    def ready(self):
        """
        Start the YouTube monitor in a background thread when Django starts.
        """
        import os
        import sys
        from django.conf import settings

        # Skip starting the monitor for management commands that don't need it
        management_commands = {
            'migrate', 'makemigrations', 'collectstatic', 'createsuperuser',
            'shell', 'dbshell', 'dumpdata', 'loaddata', 'flush', 'test',
        }
        if len(sys.argv) > 1 and sys.argv[1] in management_commands:
            return

        # Avoid running the monitor twice when using runserver with auto-reloader
        # (runserver spawns a parent reloader process + child worker process;
        # we only want the monitor in the child worker.)
        if 'runserver' in sys.argv and os.environ.get('RUN_MAIN') != 'true':
            return

        # Initialize the LLM WIKI documentation reader for mandatory workflow
        try:
            from .documentation_reader import LLMDocumentationReader
            self.doc_reader = LLMDocumentationReader()
        except ImportError:
            self.doc_reader = None

        from .monitor_runner import start_monitor_thread
        from .models import GlobalSettings
        settings_obj = GlobalSettings.get_settings()
        if settings_obj.monitoring_enabled:
            start_monitor_thread()

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'notifier_app'
