import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'youtube_notifier.settings')
django.setup()

from notifier_app.models import GlobalSettings
import requests

settings = GlobalSettings.get_settings()

# Basic me endpoint to verify the token works
url = "https://graph.facebook.com/v26.0/me"
params = {'access_token': settings.facebook_access_token}
try:
    resp = requests.get(url, params=params, timeout=10)
    print("Basic me endpoint:", resp.json())
except Exception as e:
    print("Error:", e)

# Check pages with correct fields
url2 = "https://graph.facebook.com/v26.0/me/accounts"
params2 = {'access_token': settings.facebook_access_token, 'fields': 'name,id,access_token,perms'}
try:
    resp2 = requests.get(url2, params=params2, timeout=10)
    data = resp2.json()
    print("\nAccounts endpoint:", data)
except Exception as e:
    print("Error:", e)
