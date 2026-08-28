# LLM Wiki

A personal knowledge base for the YouTube Notifier project, maintained by Claude.

## Purpose

Track everything about YouTube API, Facebook API, Discord, Django, and related technologies used in the project. Build a living reference that grows with each source and question.

## How to Use

### Adding Sources
Drop documents into `raw/sources/` and tell Claude to process them:
> "Process the file in raw/sources/"

### Asking Questions
Ask Claude directly — it will search the wiki and synthesize answers:
> "How do I authenticate with Facebook Graph API?"

### Viewing the Wiki
Open this folder in Obsidian for the best experience:
- Graph view shows connections between pages
- Follow `[[links]]` to explore related topics
- Check `log.md` for activity history

## Structure

| Folder | Purpose |
|--------|---------|
| `raw/sources/` | Original documents (read-only) |
| `wiki/pages/wiki/` | Claude-generated knowledge pages |
| `wiki/pages/wiki/99-Clippings/` | Raw web clippings (awaiting processing) |
| `wiki/assets/` | Images and downloads |

## Wiki Pages (v1.0)

### Project (3 pages)
- [[Home]] — Main navigation
- [[Project Overview]] — System objectives and workflow
- [[Requirements]] — Functional and non-functional requirements
- [[Scope]] — In-scope and out-of-scope items

### Architecture (5 pages)
- [[System Architecture]] — High-level design
- [[Event Flow]] — Data flow diagrams
- [[Component Architecture]] — Django app structure
- [[Data Flow]] — Configuration and event flows
- [[Error Handling]] — Error categories and recovery

### Features (7 pages)
- [[Channel Management]] — YouTube channel CRUD
- [[YouTube Event Detection]] — Polling-based detection
- [[Video Processing]] — New video handling
- [[Live Stream Processing]] — Live stream detection
- [[Facebook Posting]] — Graph API integration
- [[Notification System]] — Discord webhooks
- [[Post History]] — Duplicate prevention

### Technical (6 pages)
- [[Technology Stack]] — Django, SQLite, APIs
- [[Backend Architecture]] — Class structure
- [[Database Design]] — ER diagram
- [[API Design]] — URL routes
- [[Authentication]] — Admin auth model
- [[Background Processing]] — Threading monitor

### Integrations (4 pages)
- [[YouTube Integration]] — API methods
- [[Facebook Integration]] — Posting and tokens
- [[Webhook]] — Future WebSub support
- [[Token Management]] — Security and rotation

### Decisions (4 pages)
- [[Technical Decisions]] — Framework choices
- [[Event Detection Strategy]] — Polling vs WebSub
- [[Duplicate Prevention]] — Database uniqueness
- [[Deployment Strategy]] — VPS vs Docker

### Development (3 pages)
- [[Development Setup]] — Installation
- [[Environment Variables]] — Settings
- [[Testing Strategy]] — Tests

### Deployment (2 pages)
- [[Deployment Architecture]] — Production design
- [[Production Checklist]] — Security and monitoring

### Research (3 pages)
- [[YouTube API Research]] — Endpoints and quota
- [[Facebook API Research]] — Posting and permissions
- [[Open Questions]] — Unresolved items

### Clippings (2 pages)
- [[YouTube]] — Raw YouTube docs (awaiting Web Clipper)
- [[Facebook]] — Raw Facebook docs (awaiting Web Clipper)

## Next Steps

1. **Research Phase** — Verify API details in [[Open Questions]]
2. **Add Clippings** — Use Obsidian Web Clipper for official docs
3. **Process Clippings** — Have Claude summarize into Research pages
4. **Finalize Decisions** — Move from "Open" to "Decided"
5. **Start Development** — Use wiki as reference for coding
