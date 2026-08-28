---
name: youtube-notifier
description: Use when the user wants to manage, configure, debug, extend, or troubleshoot the YouTube Notifier system. Covers YouTube channel management, Facebook posting, Discord notifications, monitor configuration, database operations, API integration, and admin interface. Use for adding new features, fixing bugs, configuring integrations, or understanding the system architecture.
version: 1.0.0
user-invocable: true
argument-hint: "[configure · add-channel · fix · extend · debug · deploy · backup] [target]"
allowed-tools:
  - Bash(python manage.py *)
  - Bash(python *.py)
---

This skill provides expertise on the YouTube Notifier project — a Django-based system that monitors YouTube channels and automatically posts to Facebook with Discord notifications.

## Project Overview

**Purpose:** Monitor YouTube channels for new videos and live streams, then automatically post to Facebook Pages and send Discord notifications.

**Tech Stack:**
- Django 6.1 with SQLite database
- YouTube Data API v3 (google-api-python-client)
- Facebook Graph API (requests)
- Discord Webhooks (requests)
- Background threading for monitoring

**Database:** SQLite (`db.sqlite3`) — all config managed via Django Admin

## Architecture

```
┌─────────────────────────────────────────┐
│           User / Admin                   │
└────────┬──────────────────────────────┘
         │ HTTP Request
┌────────▼──────────────────────────────┐
│       Django Web Application          │
│  ┌──────────────┐  ┌──────────────┐  │
│  │ Admin Site   │  │ Home View    │  │
│  └──────────────┘  └──────────────┘  │
└────────┬──────────────────────────────┘
         │
┌────────▼──────────────────────────────┐
│       Background Monitor Thread       │
│  ┌──────────────┐  ┌──────────────┐  │
│  │ YouTube API  │  │ Event Check  │  │
│  └──────────────┘  └──────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  │
│  │ FB Poster    │  │ Discord Log  │  │
│  └──────────────┘  └──────────────┘  │
└────────┬──────────────────────────────┘
         │
┌────────▼──────────────────────────────┐
│           SQLite Database             │
│  Settings | Channels | Logs | Presets │
└───────────────────────────────────────┘
```

## Key Files

| File | Purpose |
|------|---------|
| `manage.py` | Django CLI entry point |
| `youtube_notifier/settings.py` | Django settings (SQLite, apps) |
| `youtube_notifier/urls.py` | URL routing |
| `notifier_app/models.py` | Database models (5 tables) |
| `notifier_app/views.py` | Home page, toggle monitoring, trigger check |
| `notifier_app/admin.py` | Django admin configuration |
| `notifier_app/monitor.py` | YouTubeMonitor class (background thread) |
| `notifier_app/monitor_runner.py` | Thread lifecycle management |
| `notifier_app/facebook_poster.py` | Facebook Graph API posting |
| `notifier_app/discord_logger.py` | Discord webhook logging |
| `notifier_app/apps.py` | App config with monitor auto-start |
| `notifier_app/fixtures/initial_data.json` | Database backup fixture |
| `.freebuff/run.md` | Dev server run instructions |

## Database Models

### GlobalSettings (Singleton)
- `youtube_api_key` — YouTube Data API v3 key
- `youtube_poll_interval` — Check interval in seconds (default: 300)
- `facebook_page_id` — Facebook Page ID
- `facebook_access_token` — Facebook Page Access Token
- `facebook_api_version` — Graph API version (default: v26.0)
- `discord_webhook_url` — Discord webhook URL
- `discord_username` — Discord message username
- `discord_avatar_url` — Discord avatar URL
- `monitoring_enabled` — Enable/disable monitor

### YouTubeChannel
- `name` — Friendly name
- `channel_id` — YouTube channel ID (UC...)
- `active` — Whether to monitor
- `created_at` — Timestamp

### PostPreset
- `name` — Preset name
- `event_type` — "video" or "live"
- `template` — Format template ({title}, {url}, {channel}, {description})
- `is_active` — Whether in use

### NotificationLog
- `log_type` — "video", "live", "error", "info"
- `status` — "success", "failed", "skipped"
- `title`, `message` — Log content
- `youtube_channel` — FK to YouTubeChannel
- `discord_sent` — Whether sent to Discord

### PostedContent
- `content_type` — "video" or "live"
- `youtube_id` — YouTube video ID
- `title`, `url` — Content info
- `channel` — FK to YouTubeChannel
- `facebook_post_id` — Facebook post ID
- `posted_at` — Timestamp

## Commands

| Command | Description |
|---------|-------------|
| `configure` | Set up Global Settings (API keys, webhooks) |
| `add-channel` | Add YouTube channel to monitor |
| `fix` | Debug and fix issues |
| `extend` | Add new features |
| `debug` | Troubleshoot problems |
| `backup` | Dump database to fixture |
| `restore` | Load fixture into database |

## Common Tasks

### Add a YouTube Channel
```python
from notifier_app.models import YouTubeChannel
YouTubeChannel.objects.create(
    name="Channel Name",
    channel_id="UC...",
    active=True
)
```

### Configure Global Settings
```python
from notifier_app.models import GlobalSettings
s = GlobalSettings.get_settings()
s.youtube_api_key = "AIza..."
s.facebook_page_id = "123..."
s.facebook_access_token = "EAAP..."
s.discord_webhook_url = "https://discord.com/api/webhooks/..."
s.save()
```

### Backup Database
```bash
python manage.py dumpdata notifier_app auth --indent 2 > notifier_app/fixtures/initial_data.json
```

### Restore Database
```bash
python manage.py loaddata notifier_app/fixtures/initial_data.json
```

### Run Server
```bash
python manage.py runserver 0.0.0.0:8000
```

## API Integration Notes

### YouTube Data API v3
- **Quota:** 10,000 units/day (default)
- **Cost:** 1 unit per `search.list`, 1 unit per `channels.list`, 1 unit per `playlistItems.list`
- **Endpoints used:** `channels.list`, `playlistItems.list`, `search.list`

### Facebook Graph API
- **Posting:** `POST /{page-id}/feed` (text) or `/{page-id}/photos` (with image)
- **Token:** Long-lived Page Access Token required
- **Permissions:** `pages_manage_posts`, `pages_read_engagement`

### Discord Webhook
- **Endpoint:** `POST /webhooks/{id}/{token}`
- **Limit:** 2000 characters per message
- **Format:** JSON with `content`, `username`, `avatar_url`

## Troubleshooting

### Monitor not starting
1. Check `monitoring_enabled` in Global Settings
2. Check `apps.py` guard logic (management commands skip monitor)
3. Check logs for YouTube API errors

### Posts not appearing on Facebook
1. Verify `facebook_page_id` and `facebook_access_token`
2. Check token hasn't expired (use Graph API Explorer)
3. Check `facebook_poster.py` logs for errors

### Discord notifications not sending
1. Verify `discord_webhook_url` is correct
2. Test webhook manually with curl
3. Check webhook hasn't been deleted/regenerated

### Data disappears on restart
1. Ensure using SQLite (`db.sqlite3`) not Docker PostgreSQL
2. Check `db.sqlite3` file permissions
3. Run `python manage.py migrate` to verify schema
