---
title: "Database Safety"
created: 2026-08-29
updated: 2026-08-29
tags: [database, safety, django, migration, lesson-learned]
sources: []
---

# Database Safety

## ⚠️ CRITICAL RULES — Read Before Any DB Operation

### Rule 1: NEVER run `makemigrations` without checking first
```
# WRONG — I did this and lost data
python manage.py makemigrations
python manage.py migrate

# RIGHT — Check first
python manage.py showmigrations
python manage.py migrate --plan
```

### Rule 2: NEVER run `migrate` on a database with production/test data without backup
```
# ALWAYS backup first
cp db.sqlite3 db.sqlite3.backup

# THEN migrate
python manage.py migrate
```

### Rule 3: NEVER use `loaddata` with fixture files that have hardcoded PKs
Fixture files with hardcoded `auth_permission` PKs will fail if content_type IDs change after migration.

### Rule 4: Check database state before ANY operation
```python
# Always verify what's in the DB before modifying
python -c "
import sqlite3
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()
c.execute('SELECT name FROM sqlite_master WHERE type=\"table\"')
for t in c.fetchall():
    c.execute(f'SELECT COUNT(*) FROM [{t[0]}]')
    print(f'{t[0]}: {c.fetchone()[0]} rows')
conn.close()
"
```

### Rule 5: When in doubt, DON'T TOUCH the database
If you're not sure what will happen, ask the user first.

## Incident Log

### 2026-08-29: Database data lost during makemigrations
- **What happened**: Ran `makemigrations` + `migrate` without checking existing data
- **Root cause**: Migration 0004 changed schema, fixture file had hardcoded content_type IDs
- **Impact**: All channels, presets, logs, settings lost
- **Fix**: Restored via ORM script
- **Prevention**: ALWAYS backup before migration, NEVER run makemigrations on live DB

## Backup Procedure
```bash
# Before any migration
cp db.sqlite3 db.sqlite3.$(date +%Y%m%d_%H%M%S).backup

# Verify backup
python -c "
import sqlite3
conn = sqlite3.connect('db.sqlite3.backup')
c = conn.cursor()
c.execute('SELECT name FROM sqlite_master WHERE type=\"table\"')
for t in c.fetchall():
    c.execute(f'SELECT COUNT(*) FROM [{t[0]}]')
    print(f'{t[0]}: {c.fetchone()[0]} rows')
conn.close()
"
```
