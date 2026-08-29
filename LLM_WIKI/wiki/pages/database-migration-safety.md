---
title: "Database Migration Safety"
created: 2026-08-29
updated: 2026-08-29
tags: [database, migration, safety, django]
---

# Database Migration Safety

## When to Use
- Before running `makemigrations` or `migrate`
- Before modifying database schema
- When restoring from fixtures
- When deploying to production

## Rules

### NEVER do these
- Run `makemigrations` without checking existing data
- Run `loaddata` with fixture files that have hardcoded PKs
- Modify database in production without backup
- Assume migration won't affect existing data

### ALWAYS do these
1. **Backup first**: `cp db.sqlite3 db.sqlite3.backup`
2. **Check current state**: Count rows in all tables
3. **Verify migration plan**: `python manage.py migrate --plan`
4. **Test on copy first** if possible

## Safe Migration Procedure
```bash
# 1. Backup
cp db.sqlite3 db.sqlite3.$(date +%Y%m%d_%H%M%S).backup

# 2. Check current state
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

# 3. Check migration plan
python manage.py migrate --plan

# 4. Apply migration
python manage.py migrate

# 5. Verify after
python manage.py showmigrations
```

## Fixture Loading
```bash
# Safe: exclude auth.permission and contenttypes
python manage.py dumpdata --exclude auth.permission --exclude contenttypes --exclude sessions --output backup.json

# Restore
python manage.py loaddata backup.json
```

## Incident History
- **2026-08-29**: Database data lost during makemigrations
  - Cause: Migration changed schema, fixture had hardcoded content_type IDs
  - Fix: Restored via ORM script
