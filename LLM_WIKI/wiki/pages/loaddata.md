---
title: "Loaddata"
created: 2026-08-29
updated: 2026-08-29
tags: [database, loaddata, fixture]
---

# Loaddata

## When to Use
- Restoring data from fixture file
- Setting up fresh database
- Deploying to new environment

## ⚠️ Warning
`loaddata` with fixture files that have hardcoded PKs (especially `auth.permission`) will fail if content_type IDs change after migration.

## Safe Method (ORM Script)
```python
import os, sys, django
os.environ['DJANGO_SETTINGS_MODULE'] = 'youtube_notifier.settings'
sys.path.insert(0, 'D:/youtube_notifier')
django.setup()

from notifier_app.models import GlobalSettings, YouTubeChannel, PostPreset

# Restore GlobalSettings
s = GlobalSettings.get_settings()
s.youtube_api_key = 'YOUR_KEY'
s.save()

# Restore channels
YouTubeChannel.objects.get_or_create(channel_id='UC...', defaults={'name': '...'})
```

## Unsafe Method (loaddata)
```bash
# May fail due to PK conflicts
python manage.py loaddata notifier_app/fixtures/initial_data.json
```

## Commands
```bash
# Check current data
python -c "import sqlite3; ..."

# Load fixture (may fail)
python manage.py loaddata notifier_app/fixtures/initial_data.json

# Dump current data
python manage.py dumpdata --exclude auth.permission --exclude contenttypes
```

## Incident History
- **2026-08-29**: loaddata failed due to content_type ID mismatch after migration
