---
title: "Dumpdata Operation"
created: 2026-08-29
updated: 2026-08-29
tags: [database, dumpdata, fixture, backup]
---

# Dumpdata Operation

## What
Export current database to JSON fixture file for backup and deployment.

## Why
- Backup current state before making changes
- Allow easy restore on fresh install
- Share data between environments

## How
```bash
# Dump all data (exclude auth.permission and contenttype to avoid PK conflicts)
python manage.py dumpdata --exclude auth.permission --exclude contenttypes --exclude sessions --output notifier_app/fixtures/initial_data.json --indent 2

# Or dump specific app
python manage.py dumpdata notifier_app --output notifier_app/fixtures/initial_data.json
```

## ⚠️ Important Notes
- **Exclude `auth.permission` and `contenttypes`** — Their PKs are tied to migration state and will cause `loaddata` failures if content_type IDs change
- **Use `--indent 2`** for readable JSON
- **Always verify after dump** — Check the file exists and has data

## Restore
```bash
python manage.py loaddata notifier_app/fixtures/initial_data.json
```
