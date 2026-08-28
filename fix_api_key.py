"""
Fix API key configuration
Run: python manage.py shell -c "exec(open('fix_api_key.py').read())"
"""
from youtube_api.models import YouTubeAPIKey
from notifier_app.models import GlobalSettings

# Disable empty keys
YouTubeAPIKey.objects.filter(key='').update(is_active=False)

# Get first valid active key
valid_key = YouTubeAPIKey.objects.filter(is_active=True).exclude(key='').first()

if valid_key:
    settings = GlobalSettings.get_settings()
    settings.youtube_api_key = valid_key.key
    settings.save()
    print(f'Fixed! Current API key: {valid_key.key[:15]}...')
else:
    print('ERROR: No valid API key found!')
