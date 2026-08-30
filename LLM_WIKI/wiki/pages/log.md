---
title: "Activity Log"
created: 2026-08-29
updated: 2026-08-29
tags: [log, activity]
---

# Activity Log

## [2026-08-29] incident | Database Data Lost During Migration
- **What happened**: Ran `makemigrations` + `migrate` without checking existing data
- **Impact**: All channels, presets, logs, settings lost
- **Root cause**: Migration changed schema, fixture file had hardcoded content_type IDs
- **Fix**: Restored via ORM script (GlobalSettings, 3 channels, preset, admin user)
- **Lesson learned**: NEVER run makemigrations on live DB without backup
- **Pages created**: [[database-safety]]

## [2026-08-29] feature | Discord Rich Embed Notifications
- **What happened**: Redesigned Discord notification format from plain text to rich embeds
- **Changes**: discord_logger.py (log_embed method), monitor.py (_log method)
- **Pages affected**: None yet

## [2026-08-29] feature | Test Webhook Button in Admin
- **What happened**: Added "Send Test Webhook" button in Django admin GlobalSettings
- **Changes**: admin.py, globalsettings_change_form.html template
- **Pages affected**: None yet

## [2026-08-29] testing | Unit Tests for DiscordLogger
- **What happened**: Created 31 test cases for log_embed() functionality
- **Changes**: tests/test_discord_logger.py
- **Pages affected**: None yet

## [2026-08-29] rule | Mandatory Workflow Rule
- **What happened**: Added MANDATORY WORKFLOW rule to CLAUDE.md
- **Rule**: 1. READ CLAUDE.md → 2. CREATE SKILL → 3. THEN WORK
- **Why**: LLM ทำผิดเพราะไม่อ่าน instructions ก่อนทำงาน
- **Pages affected**: [[index]], CLAUDE.md

## [2026-08-29] operation | Dumpdata
- **What happened**: Exported database to fixture file
- **File**: notifier_app/fixtures/initial_data.json (43 objects)
- **Excluded**: auth.permission, contenttypes, sessions (to avoid PK conflicts)
- **Pages created**: [[dumpdata]]

## [2026-08-29] skill-creation | Project Skills Created
- **What happened**: Analyzed project and created 5 essential skills
- **Skills created**:
  - [[database-migration-safety]] — Safe migration procedures
  - [[django-development]] — Django patterns and best practices
  - [[api-integration]] — YouTube, Facebook, Discord API patterns
  - [[testing-strategy]] — pytest setup and mocking
  - [[deployment]] — Docker and production setup
- **Pages affected**: [[index]], [[project-analysis-and-skill-creation]]

## [2026-08-29] bugfix | Pytest Database Issue Fixed
- **What happened**: Running pytest caused main database to lose all data
- **Root cause**: `clean_db_after_each` fixture used `transactional_db` which affected main database
- **Fix**: Removed `clean_db_after_each` fixture entirely
- **Verification**: 31 tests passed, database preserved after tests
- **Pages created**: [[pytest-database-issue]]

## [2026-08-30] feature | Facebook Token Auto-Refresh Fixed
- **Problem:** Page Token expired, auto-refresh failed with "#100 accounts field not found"
- **Root cause:** Facebook Graph API v26.0 removed `/me/accounts` endpoint without `pages_show_list` permission
- **Fix:** Changed to use `/v26.0/{page_id}?fields=access_token` endpoint directly
- **Files modified:** facebook_poster.py, admin.py, globalsettings_change_form.html
- **New command:** `python manage.py setup_facebook_refresh --user-token <TOKEN>`
- **Result:** Auto-refresh working, token valid until 29 Oct 2026

## [2026-08-30] database | DumpData Backup
- **Command:** `python manage.py dumpdata --exclude auth.permission --exclude contenttypes --exclude sessions`
- **Output:** notifier_app/fixtures/backup_20260830.json (25 KB)
- **Records:** 1 GlobalSettings, 3 YouTubeChannels, 1 PostPreset, 8 NotificationLogs, 5 PostedContents, 60 ChannelCheckLogs, 3 YouTubeAPIKeys
- **What happened**: Deleted all data and reloaded from fixture
- **Method**: ORM script (not loaddata)
- **Result**: 3 channels, 1 GlobalSettings, 1 preset
- **Pages created**: [[delete-and-reload]]
