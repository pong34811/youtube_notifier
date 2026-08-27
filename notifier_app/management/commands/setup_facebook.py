"""
Django management command to configure Facebook settings.
Usage: python manage.py setup_facebook --page-id <ID> --token <TOKEN> [--api-version v18.0]
"""

from django.core.management.base import BaseCommand
from notifier_app.models import GlobalSettings


class Command(BaseCommand):
    help = "Configure Facebook Page ID, Access Token, and API version in GlobalSettings"

    def add_arguments(self, parser):
        parser.add_argument("--page-id", required=True, help="Facebook Page ID")
        parser.add_argument("--token", required=True, help="Facebook Page Access Token")
        parser.add_argument("--api-version", default="v26.0", help="Facebook Graph API version (default: v26.0)")

    def handle(self, *args, **options):
        settings = GlobalSettings.get_settings()
        settings.facebook_page_id = options["page-id"].strip()
        settings.facebook_access_token = options["token"].strip()
        settings.facebook_api_version = options["api-version"].strip()
        settings.save()

        self.stdout.write(self.style.SUCCESS("Facebook settings saved successfully!"))
        self.stdout.write(f"Page ID : {settings.facebook_page_id}")
        self.stdout.write(f"API ver : {settings.facebook_api_version}")
        self.stdout.write(f"Token   : {'*' * 12} (hidden)")