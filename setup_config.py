import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'youtube_notifier.settings')
django.setup()

from notifier_app.models import GlobalSettings, YouTubeChannel, PostPreset

# 1. Update Global Settings
settings = GlobalSettings.get_settings()
settings.youtube_api_key = 'AIzaSyCxc3tHMJAkrJJ1KL9beLdYPK3EdG5JMO0'
settings.facebook_page_id = '61574015827765'
settings.facebook_access_token = 'EAAPYfLgqhysBSU1ZADDKQXCAxOkVzyGOBmdARa8B3kBhu63mdj3uURtZBjQu8AvURtBIfkNzZBrWF6NTxkhZBgDnJRinmFNESRT6ZC92MYvuir7oL0AnKx6mXwKAusAvKtUcBo9NNqlZCHfWU99DVKs4zZAwt7NY8vsQ4Gdrfq6EZBYvxOyOeO9PX4buTZAnGbctES15PMFLC5nV0vuoI3CyfxHzCLZCInZC0Mz8NZAC4AZDZD'
settings.facebook_api_version = 'v26.0'
settings.discord_webhook_url = 'https://discord.com/api/webhooks/1542420828430409799/klvs3EngRyUK5hWdwiWDDsLvHKINxISFPVgqy4I_9qA3ss5g3CFmToeQs9HXdYwWdFze'
settings.monitoring_enabled = True
settings.youtube_poll_interval = 60
settings.save()
print("SUCCESS: Global Settings updated.")

# 2. Add Test YouTube Channel (Google Developers)
channel, created = YouTubeChannel.objects.get_or_create(
    channel_id='UC_x5XG1OV2P6uZZ5FSM9Ttw',
    defaults={'name': 'Google Developers', 'active': True}
)
if not created:
    channel.active = True
    channel.save()
print(f"SUCCESS: YouTube Channel '{channel.name}' configured.")

# 3. Ensure Default Presets Exist
video_preset, _ = PostPreset.objects.get_or_create(
    event_type='video',
    name='Default Video Preset',
    defaults={
        'template': '🎬 Video ใหม่: {title}\nชมเลย: {url}',
        'is_active': True
    }
)

live_preset, _ = PostPreset.objects.get_or_create(
    event_type='live',
    name='Default Live Preset',
    defaults={
        'template': '🔴 Live สตรีมกำลังมา: {title}\nดูสดที่นี่: {url}',
        'is_active': True
    }
)
print("SUCCESS: Post presets verified.")
