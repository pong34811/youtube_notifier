import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'youtube_notifier.settings')
django.setup()

from notifier_app.models import GlobalSettings
import requests

settings = GlobalSettings.get_settings()

# Check what the token can access (user profile)
print("--- Checking User Profile (to verify token) ---")
url = "https://graph.facebook.com/v26.0/me"
params = {
    'access_token': settings.facebook_access_token,
    'fields': 'id,name,email'
}
try:
    resp = requests.get(url, params=params, timeout=10)
    print("User Profile Response:", resp.json())
except Exception as e:
    print("Error:", e)

# Check pages the user manages
print("\n--- Checking Facebook Pages ---")
url2 = "https://graph.facebook.com/v26.0/me/accounts"
params2 = {'access_token': settings.facebook_access_token}
try:
    resp2 = requests.get(url2, params=params2, timeout=10)
    data = resp2.json()
    if 'data' in data:
        print(f"Pages found: {len(data['data'])}")
        for page in data['data']:
            print(f"  Name: {page['name']}, ID: {page['id']}")
    else:
        print("Response:", data)
except Exception as e:
    print("Error:", e)
