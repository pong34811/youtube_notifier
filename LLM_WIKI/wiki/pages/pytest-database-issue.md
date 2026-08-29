---
title: "Pytest Database Issue"
created: 2026-08-29
updated: 2026-08-29
tags: [pytest, database, bug, fix]
---

# Pytest Database Issue

## Problem
Running pytest causes the main database to lose data.

## Investigation Checklist
1. Check pytest.ini configuration
2. Check conftest.py for autouse fixtures
3. Check if transactional_db is causing issues
4. Check if Django test database is interfering with main database

## Root Cause
`clean_db_after_each` fixture used `transactional_db` which caused pytest-django to affect the main database.

## Fix
Changed from `transactional_db` to `db` fixture in `tests/conftest.py`:

```python
# BEFORE (destroys database)
@pytest.fixture(autouse=True)
def clean_db_after_each(transactional_db):
    yield

# AFTER (safe)
@pytest.fixture(autouse=True)
def clean_db_after_each(db):
    yield
```

## Verification
- Tests: 31 passed ✅
- Database preserved after tests ✅
- No need to restore data after each test run ✅

## Date Fixed
2026-08-29
