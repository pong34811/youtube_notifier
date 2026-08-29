---
title: "Delete and Reload Data"
created: 2026-08-29
updated: 2026-08-29
tags: [database, delete, reload, reset]
---

# Delete and Reload Data

## When to Use
- Resetting database to clean state
- Fixing corrupted data
- Starting fresh

## Procedure
1. Backup first: `cp db.sqlite3 db.sqlite3.backup`
2. Delete data using ORM (safe way)
3. Reload from fixture using ORM (not loaddata)

## Safe Method (ORM Script)
```python
from notifier_app.models import *
YouTubeChannel.objects.all().delete()
PostPreset.objects.all().delete()
NotificationLog.objects.all().delete()
# Then reload using get_or_create
```

## Unsafe Method (loaddata)
```bash
# May fail due to PK conflicts
python manage.py loaddata fixture.json
```

## ⚠️ Warning
- Always backup before deleting
- Never delete GlobalSettings (it's a singleton)
- Use ORM, not raw SQL
