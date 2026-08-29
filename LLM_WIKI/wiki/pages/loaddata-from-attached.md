---
title: "Loaddata from Attached Fixture"
created: 2026-08-29
updated: 2026-08-29
tags: [database, loaddata, fixture]
---

# Loaddata from Attached Fixture

## What
User provided a fixture file with all project data to load into database.

## Fixture Contents
- admin.logentry (6 entries)
- auth.user (1 entry - admin)
- notifier_app.globalsettings (1 entry)
- notifier_app.youtubechannel (3 entries)
- notifier_app.postpreset (1 entry)
- notifier_app.notificationlog (4 entries)
- notifier_app.channelchecklog (25 entries)
- notifier_app.postedcontent (1 entry)
- youtube_api.youtubeapikey (3 entries)

## ⚠️ Warning
This fixture has hardcoded PKs and content_type IDs that may conflict with current database state.

## Safe Method
Use ORM script to load data, not `loaddata` command.
