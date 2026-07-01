# Job Finder Engine

**An overpowered, self-contained job search system.** FastAPI + React + ML matching + application tracking + auto-apply pipeline.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the backend
python -m app.main

# Visit http://localhost:5002
```

## Architecture

| Layer | Tech | Port |
|-------|------|------|
| Backend | FastAPI (async) | 5002 |
| Frontend | React + Vite + Tailwind | 5173 (dev) |
| Database | SQLite (via SQLAlchemy) | — |
| ML Engine | DeepSeek V4 Flash (OpenRouter) | — |
| Scrapers | httpx + Bright Data + LinkedIn guest API | — |
| Scheduler | APScheduler | — |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/jobs` | GET | List/search/filter jobs |
| `/api/jobs/{id}` | GET | Job details |
| `/api/jobs/{id}` | PATCH | Update job (notes, apply status) |
| `/api/applications` | GET | List applications |
| `/api/applications` | POST | Create application (mark applied) |
| `/api/applications/{id}` | PATCH | Update application status |
| `/api/applications/stats` | GET | Pipeline kanban stats |
| `/api/applications/{id}/follow-up` | POST | Record follow-up interaction |
| `/api/resumes` | GET | List resume variants |
| `/api/resumes/{id}` | GET | Full resume content |
| `/api/cover-letters` | GET | List cover letters |
| `/api/stats` | GET | Dashboard aggregate stats |

## Project Structure

```
job-finder-engine/
├── app/
│   ├── __init__.py        # FastAPI app + lifespan
│   ├── config.py          # Settings (Pydantic)
│   ├── database.py        # SQLAlchemy setup
│   ├── models/            # Data models
│   ├── api/               # API routes
│   ├── ml/                # ML matching engine
│   ├── scrapers/          # Job scrapers + prefilter
│   ├── scheduler/         # APScheduler jobs
│   └── resume/            # Resume tailoring
├── frontend/              # React SPA (Phase 2)
├── presets/               # Agentic OS bridge
├── scripts/               # Utility scripts
├── requirements.txt
└── .gitignore
```

## Phases

| Phase | Focus | Status |
|-------|-------|--------|
| 1 | Foundation (repo, models, API, backend scaffold) | ✅ Done |
| 2 | Core Engine (ML matcher, scrapers, scheduler, dashboard UI) | 🔄 Next |
| 3 | Apply Pipeline (resume tailoring, cover letters, tracking) | 📋 Planned |
| 4 | Intelligence (market trends, warm leads, interview prep) | 📋 Planned |
| 5 | Auto-Apply (browser automation) | 📋 Planned |

## Key Differences from v1 (job-dashboard)

- **Async scrapers** (httpx, not Selenium) — faster, lower resource usage
- **FastAPI** (not Flask) — auto-docs, async, WebSocket-ready
- **Structured application pipeline** (kanban, not just "applied" checkbox)
- **EnhancedMLMatcher** with degree penalties built-in
- **Resume tailoring** API + LLM generation
- **Cover letter generation** per job
- **Follow-up scheduling** with automated reminders
- **Market intelligence** database
- **SLOPSLAYER-compliant** UI design
