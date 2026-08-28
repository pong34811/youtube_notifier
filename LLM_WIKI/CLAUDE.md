# LLM Wiki Schema

This wiki is a persistent knowledge base maintained by Claude. You write and maintain it — the user curates sources and asks questions.

## Directory Structure

```
LLM_WIKI/
├── CLAUDE.md          # This file — your operating instructions
├── README.md          # Project overview
├── raw/
│   └── sources/       # Immutable source documents (user drops files here)
└── wiki/
    └── pages/
        ├── index.md   # Content catalog of all pages
        ├── log.md     # Chronological activity log
        └── .gitkeep   # Keep the directory
```

## Conventions

### Page Naming
- Use kebab-case: `youtube-api-quickstart.md`
- Entity pages: `<entity-name>.md` (e.g., `facebook-api.md`)
- Concept pages: `<concept-name>.md` (e.g., `real-time-notification.md`)
- Comparison pages: `<entity-a>-vs-<entity-b>.md`

### Page Format (frontmatter)
```markdown
---
title: "Page Title"
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags: [tag1, tag2]
sources: [source1.md, source2.md]
---

# Page Title

Content here...
```

### Cross-References
Use Obsidian-style links: `[[page-name]]` or `[[page-name|display text]]`

### Log Format
```markdown
## [YYYY-MM-DD] ingest | Source Name
- Source type: article/paper/documentation
- Key takeaways: bullet points
- Pages updated: [[page1]], [[page2]]

## [YYYY-MM-DD] query | Question Summary
- Question: what was asked
- Answer type: summary/table/chart/slide
- Pages consulted: [[page1]], [[page2]]
```

## Operations

### Ingest a New Source
1. User drops a file in `raw/sources/`
2. Read and understand the source
3. Write a `sources/<name>.md` summary page
4. Update/create relevant entity and concept pages
5. Update `index.md`
6. Append entry to `log.md`

### Answer a Query
1. Read `index.md` first to find relevant pages
2. Read relevant pages
3. Synthesize an answer with citations: `[[page-name]]`
4. If the answer is valuable, save it as a new wiki page and update the index

### Lint the Wiki
Run periodically to check for:
- Orphan pages (no inbound links)
- Stale claims (contradicted by newer sources)
- Missing cross-references
- Important concepts without pages
- Data gaps that need new sources

## Rules
- Never modify files in `raw/sources/`
- Always update `index.md` when creating or modifying pages
- Always append to `log.md` (never overwrite)
- Keep pages concise and well-structured
- Use frontmatter on every page
- Flag contradictions between sources explicitly
