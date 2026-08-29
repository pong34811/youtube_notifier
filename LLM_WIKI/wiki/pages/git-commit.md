---
title: "Git Commit"
created: 2026-08-29
updated: 2026-08-29
tags: [git, commit, version-control]
---

# Git Commit

## When to Use
- Saving changes to version control
- Creating checkpoint before risky operations
- Sharing code with team

## Procedure
1. Check status: `git status`
2. Review changes: `git diff`
3. Stage files: `git add <files>`
4. Commit: `git commit -m "message"`

## Safety Rules
- **Review staged changes** before commit
- **Use descriptive commit messages**
- **Don't commit sensitive data** (API keys, tokens)
- **Check branch** before committing

## Commit Message Format
```
<type>: <description>

<body>

<footer>
```

Types: feat, fix, docs, style, refactor, test, chore

## Commands
```bash
# Check status
git status

# Stage specific files
git add file1.py file2.py

# Stage all changes
git add .

# Commit
git commit -m "feat: add Discord rich embed notifications"

# Push
git push origin <branch>
```

## What to Commit
- ✅ Source code changes
- ✅ Documentation updates
- ✅ Test files
- ✅ Configuration files (non-sensitive)
- ❌ Database files (*.sqlite3)
- ❌ API keys, tokens
- ❌ __pycache__ directories
- ❌ Log files
