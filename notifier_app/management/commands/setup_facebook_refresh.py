"""
Django management command to configure Facebook token auto-refresh.
Usage: python manage.py setup_facebook_refresh --user-token <TOKEN>

This sets up the User Access Token needed for automatic Page Token refresh.
"""

import argparse
from django.core.management.base import BaseCommand
from notifier_app.models import GlobalSettings


class Command(BaseCommand):
    help = "Configure Facebook token auto-refresh with a User Access Token"

    def add_arguments(self, parser):
        parser.add_argument(
            "--user-token",
            required=True,
            help="Long-lived User Access Token from Facebook Graph API Explorer"
        )
        parser.add_argument(
            "--verbose",
            action="store_true",
            help="Show detailed token information"
        )

    def handle(self, *args, **options):
        from notifier_app.facebook_poster import FacebookPoster

        settings = GlobalSettings.get_settings()
        user_token = options["user_token"].strip()

        self.stdout.write("Configuring Facebook token auto-refresh...")

        # Save the user token first
        settings.facebook_user_access_token = user_token
        settings.save(update_fields=["facebook_user_access_token"])
        self.stdout.write(self.style.SUCCESS(f"✓ User Access Token saved"))

        if not options["verbose"]:
            self.stdout.write(self.style.WARNING(
                "Token saved. Run 'setup_facebook_refresh --user-token <TOKEN> --verbose' "
                "to test the connection."
            ))
            return

        # Test the token
        poster = FacebookPoster(settings)

        self.stdout.write("\nTesting User Access Token...")
        user_id = poster.get_user_id()
        if user_id:
            self.stdout.write(self.style.SUCCESS(f"✓ User ID: {user_id}"))
        else:
            self.stdout.write(self.style.ERROR(f"✗ Failed to get User ID: {poster.last_error}"))

        self.stdout.write("\nChecking Page Token Status...")
        status = poster.check_token_expiry()
        self.stdout.write(f"  Valid: {status['is_valid']}")
        self.stdout.write(f"  Expires: {status['expires_at']}")
        self.stdout.write(f"  Days remaining: {status['days_remaining']}")
        self.stdout.write(f"  Needs refresh: {status['needs_refresh']}")

        if status["needs_refresh"] or not status["is_valid"]:
            self.stdout.write("\nAttempting auto-refresh...")
            success = poster.refresh_page_token(settings)
            if success:
                new_status = poster.check_token_expiry()
                self.stdout.write(self.style.SUCCESS(
                    f"✓ Refresh successful! Token valid until: {new_status['expires_at']}"
                ))
            else:
                self.stdout.write(self.style.ERROR(
                    f"✗ Refresh failed: {poster.last_error}"
                ))

        self.stdout.write("\n" + "=" * 50)
        self.stdout.write("Current configuration:")
        self.stdout.write(f"  Page ID     : {settings.facebook_page_id}")
        self.stdout.write(f"  App ID      : {settings.facebook_app_id}")
        self.stdout.write(f"  API Version : {settings.facebook_api_version}")
        self.stdout.write(f"  User Token  : {'{' * 12}... (saved)")
