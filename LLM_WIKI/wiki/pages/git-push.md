---
title: "Git Push"
created: 2026-08-29
updated: 2026-08-29
tags: [git, push, deployment]
---

# Git Push

## When to Use
- Pushing changes to remote repository
- Deploying code changes

## Procedure
1. Check current status: `git status`
2. Review changes: `git diff`
3. Stage changes: `git add <files>`
4. Commit with message: `git commit -m "message"`
5. Push to remote: `git push`

## Safety Rules
- **NEVER force push** without explicit user approval
- **Check branch** before pushing: `git branch`
- **Review staged changes** before commit
- **Use descriptive commit messages**

## Commands
```bash
# Check status
git status

# Stage specific files
git add file1.py file2.py

# Stage all changes
git add .

# Commit
git commit -m "Description of changes"

# Push
git push origin <branch>

# Force push (DANGEROUS - need approval)
git push --force-with-lease origin <branch>
```
