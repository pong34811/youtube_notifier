---
title: "API Integration"
created: 2026-08-29
updated: 2026-08-29
tags: [api, youtube, facebook, discord, integration]
---

# API Integration

## When to Use
- Working with YouTube Data API
- Working with Facebook Graph API
- Working with Discord webhooks
- Modifying API calls or handlers

## YouTube Data API v3

### Quota Costs
- `channels.list`: 1 unit
- `playlistItems.list`: 1 unit
- `search.list`: 100 units (expensive!)

### Quota Management
```python
QUOTA_COST_THRESHOLD = 0.8  # Rotate when > 80% used

def _check_quota_and_rotate(self):
    key_obj = YouTubeAPIKey.objects.get(key=current_key)
    if key_obj.is_quota_low(QUOTA_COST_THRESHOLD):
        self._try_rotate_key()
```

### Error Handling
```python
from googleapiclient.errors import HttpError

try:
    response = youtube.channels().list(...).execute()
except HttpError as e:
    if e.resp.status == 429:  # Rate limit
        self._try_rotate_key(e)
    else:
        logger.error(f"YouTube error: {e}")
```

## Facebook Graph API

### Posting with Image
1. Download image from source
2. Upload to Facebook using multipart form
3. Handle errors and fallback to text-only

### Token Management
- Use long-lived tokens
- Store in GlobalSettings model
- Never commit tokens to git

## Discord Webhooks

### Rich Embeds
```python
embed = {
    'title': 'Video Title',
    'description': 'Description',
    'color': 0x2ECC71,  # Green
    'fields': [
        {'name': 'Channel', 'value': 'Channel Name', 'inline': True},
        {'name': 'Link', 'value': '[Watch](https://youtube.com/...)', 'inline': True},
    ],
    'thumbnail': {'url': 'https://img.youtube.com/...'},
    'footer': {'text': 'YouTube → Facebook Notifier'},
    'timestamp': '2026-08-29T00:00:00+00:00',
}

payload = {
    'username': 'Bot Name',
    'embeds': [embed],
}
```

### Character Limits
- Plain text: 2000 characters
- Embed description: 4096 characters
- Field value: 1024 characters

## Error Handling Pattern
```python
try:
    response = requests.post(url, json=payload, timeout=15)
    response.raise_for_status()
    return True
except requests.exceptions.RequestException as e:
    logger.error(f"API error: {e}")
    return False
```
