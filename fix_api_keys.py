"""
Script to clean up empty API keys and fix configuration.
Run this script manually to fix the API key database.
"""
import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'youtube_notifier.settings')
django.setup()

from youtube_api.models import YouTubeAPIKey
from notifier_app.models import GlobalSettings

def main():
    print("=" * 60)
    print("YouTube API Key Cleanup & Verification")
    print("=" * 60)

    # Step 1: Check current state
    print("\n[Step 1] Current API Keys in Database:")
    all_keys = list(YouTubeAPIKey.objects.all())
    print(f"  Total records: {len(all_keys)}")

    for k in all_keys:
        key_display = k.key[:20] + "..." if k.key and len(k.key) > 20 else (k.key or "(empty)")
        print(f"  - ID {k.id}: {key_display} | Active: {k.is_active}")

    # Step 2: Find and remove empty keys
    empty_keys = YouTubeAPIKey.objects.filter(key='')
    if empty_keys.exists():
        print(f"\n[Step 2] Found {empty_keys.count()} empty key record(s) - removing...")
        empty_keys.delete()
        print("  Removed successfully!")
    else:
        print("\n[Step 2] No empty keys found.")

    # Step 3: Show valid keys
    valid_keys = list(YouTubeAPIKey.objects.filter(key__isnull=False, key!=''))
    print(f"\n[Step 3] Valid API Keys:")
    for k in valid_keys:
        print(f"  - ID {k.id}: {k.key[:15]}... | Active: {k.is_active} | Quota: {k.quota_used_today}/{k.daily_quota}")

    # Step 4: Check current active key in settings
    settings = GlobalSettings.get_settings()
    current_key = settings.youtube_api_key
    print(f"\n[Step 4] Current Settings:")
    print(f"  Active Key in GlobalSettings: {current_key[:15] + '...' if current_key else 'None'}")

    # Step 5: Find the active key in database
    active_key_in_db = YouTubeAPIKey.objects.filter(key=current_key, is_active=True).first()
    if active_key_in_db:
        print(f"  Found in database: ID {active_key_in_db.id}")
    else:
        print("  WARNING: Active key not found in database!")

    # Step 6: Check if we have backup keys
    backup_keys = YouTubeAPIKey.objects.filter(is_active=True).exclude(key=current_key)
    print(f"\n[Step 5] Backup Keys Available: {backup_keys.count()}")
    for k in backup_keys:
        print(f"  - ID {k.id}: {k.key[:15]}...")

    if backup_keys.count() == 0:
        print("\n  WARNING: No backup keys available! System cannot auto-rotate.")
        print("  Please add another API key in Django Admin.")

    print("\n" + "=" * 60)
    print("Cleanup completed!")
    print("=" * 60)

if __name__ == '__main__':
    main()
