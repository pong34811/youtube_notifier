---
title: "Wiki Index"
created: 2026-08-29
updated: 2026-08-29
tags: [index, navigation]
---

# Wiki Index

## Pages

### Safety & Operations
- [[database-safety]] — ⚠️ CRITICAL: Rules for database operations. Read before any DB change.
- [[database-migration-safety]] — Safe migration procedures and backup strategies
- [[dumpdata]] — How to export/restore database fixture

### Development
- [[django-development]] — Django patterns and best practices for this project
- [[api-integration]] — YouTube, Facebook, Discord API patterns
- [[testing-strategy]] — pytest setup, mocking, fixtures
- [[deployment]] — Docker, production setup, environment variables

### Project
- [[../README|Project Overview]] — System objectives and workflow
- [[project-analysis-and-skill-creation]] — Project analysis and skill creation process

## Quick Reference

### BEFORE ANY WORK — MANDATORY WORKFLOW:
1. **READ** CLAUDE.md (operating instructions)
2. **CREATE SKILL** (wiki page บันทึกสิ่งที่จะทำ)
3. **THEN WORK** (ค่อยลงมือทำ)

**ห้ามข้ามขั้นตอน ห้ามทำก่อนอ่าน ห้ามทำก่อนสร้าง skill**

### Before ANY database operation:
1. Read [[database-safety]]
2. Backup: `cp db.sqlite3 db.sqlite3.backup`
3. Check current state
4. Proceed with caution

### Before ANY code change:
1. Read LLM_WIKI/CLAUDE.md (operating instructions)
2. Check existing tests
3. Don't break what works
