import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'youtube_notifier.settings')
django.setup()

from notifier_app.models import GlobalSettings
import requests

settings = GlobalSettings.get_settings()

print("--- Checking accessible Facebook Pages ---")
url = "https://graph.facebook.com/v26.0/me/accounts"
params = {'access_token': settings.facebook_access_token}

try:
    resp = requests.get(url, params=params, timeout=10)
    data = resp.json()

    if 'data' in data:
        print(f"Found {len(data['data'])} pages:")
        for page in data['data']:
            print(f"- Page Name: {page['name']}")
            print(f"  Page ID:   {page['id']}")
            print(f"  Access Token: {page['access_token'][:10]}...")
            print("-" * 20)
    else:
        print("No pages found or Error:", data)
except Exception as e:
    print("Error connecting to Facebook API:", e)
