═══ ROUND TABLE SYNTHESIS ═══
Topic: Job Finder Engine — Design & Build
Date: 2026-07-01
Convened by: Liaison (on behalf of Peter Byrnes)
Attendees: CEO, Automation-Architect, DevOps-Engineer, Agentic-OS-Manager, Creative-Director, Data-Analyst, Researcher, Liaison
Status: ✅ Complete — repo initialized, build started

---

## ═══ EXECUTIVE SUMMARY ═══

### The Problem
The current job search system is fragmented across 4 projects, has 5,052 jobs in DB but **only 2 applications submitted**. The system finds jobs but doesn't convert them into interviews. The existing Flask dashboard is functional but aging, and Peter wants an "overpowered" self-contained system.

### The Solution
**Job Finder Engine** — a standalone, self-contained FastAPI + React job search system at `~/projects/job-finder-engine/` with:
- Async job scraping (Bright Data + LinkedIn guest API + Indeed via proxy)
- ML matching via DeepSeek V4 Flash on OpenRouter (with EnhancedMLMatcher degree penalties)
- Auto-apply pipeline (browser automation + resume tailoring)
- Application tracking kanban
- Interview preparation engine
- Market intelligence dashboard
- Built from scratch as its own git repo

### Key Decision: Standalone Kernel (not Agentic OS plugin)
→ **Standalone FastAPI app on port 5002**, with optional Agentic OS registration via agent preset.

---

## ═══ DECISIONS ═══

### Decision 1: Standalone Kernel vs Agentic OS Plugin → **Standalone Kernel**

| Option | Pros | Cons |
|--------|------|------|
| **Standalone Kernel** ✅ | Self-contained, own port, own data, own lifecycle. Easy to launch. Can add Agentic OS registration later as a lightweight bridge. | One more service to manage. |
| Agentic OS Plugin | Tighter integration with task scheduler + memory. | Tight coupling. Can't easily add complex UI. Peter said "self-contained repo". Agentic OS runs on Flask 8082 and is a task runner, not a full app host. |

**Verdict:** Build as a standalone FastAPI app on port 5002. Add a presets/ entry for Agentic OS (`job-finder-engine.yaml`) so it can be launched/health-checked via Agentic OS. Best of both worlds.

### Decision 2: Web App vs Desktop App → **Web App (Primary) + Desktop Path**

Start as FastAPI + React SPA (port 5002). Desktop packaging via the `desktop-gui-development` skill can come in v2 if needed. The FastAPI backend can be wrapped in a Windows-native Electron/pywebview shell later without changing the core.

### Decision 3: Architecture Stack

| Layer | Choice | Why |
|-------|--------|-----|
| Backend | **FastAPI** (async) | Modern, auto-docs, async I/O for scraping, WebSocket support for live updates. Replace Flask. |
| Database | **SQLite + SQLAlchemy** | Same as current (portable, zero-infra). Migration path to PostgreSQL if needed. |
| Frontend | **React + Vite + Tailwind** | SLOPSLAYER-compliant light theme, component-based, fast dev cycle. |
| ML Engine | **OpenRouter/DeepSeek V4 Flash** | Already proven in current dashboard. EnhancedMLMatcher with degree penalties. |
| Scraping | **httpx + Bright Data proxy + LinkedIn guest API** | Async HTTP, not Selenium. Bright Data for Indeed/Glassdoor. |
| Scheduler | **APScheduler** | Same as current, proven reliable. |
| Auto-apply | **Browser-Use or Playwright** | Browser automation for actual job applications. Not in v1 core — build after tracking pipeline. |
| Git | **GitHub** | `byrnespe/job-finder-engine` |

### Decision 4: What Makes It "Overpowered"

The current system is a scraper + score + dashboard. The Engine adds:

| Feature | Current | Engine | Impact |
|---------|---------|--------|--------|
| Scraping | 1 source (LinkedIn) + occasional imports | LinkedIn + Bright Data + Indeed + Google Jobs API + RSS feeds | 5x more leads |
| Matching | Single LLM pass with truncated descriptions | ML ensemble + title/company heuristics + degree detector + salary validator | Realistic scores |
| Application tracking | None (2 apps total) | Kanban pipeline: Wishlist → Applied → Phone Screen → Interview → Offer → Reject | Visibility into pipeline |
| Resume tailoring | Manual script | Per-job auto-tailoring via LLM + master resume variants | Higher interview rate |
| Cover letters | Strategy doc only | Per-job auto-generated cover letters | Faster apply |
| Auto-apply | Manual URL open + checkbox | Browser-automated submission (v2) | Scale to 5+ apps/day |
| Interview prep | None | Company research + role-specific prep + practice questions | Better conversion |
| Follow-up scheduler | None | Automated follow-ups at +3d, +7d, +14d | Keep pipeline moving |
| Market intelligence | None | Which companies/roles are hot, salary trends, hiring velocity | Strategic direction |
| Warm leads | None (all jobs same priority) | Freshness scoring + no-degree detection + high fit = priority queue | Apply to what's winnable |
| Reporting | Manual JSON/CSV exports | Real-time dashboard + weekly reports + Slack/Telegram pushes | Accountability |

---

## ═══ ARCHITECTURE ═══

```
┌────────────────────────────────────────────────┐
│              Job Finder Engine                   │
│              fastapi + react                     │
│                  :5002                            │
└────────────────────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         ▼               ▼               ▼
┌─────────────────┐ ┌──────────┐ ┌──────────────┐
│   FastAPI API    │ │ React SPA │ │  Scheduler   │
│   (backend)      │ │ (frontend)│ │ (APScheduler)│
│                  │ │          │ │              │
│ - /api/jobs      │ │ - Dashboard │ │ - Scrape 2x/day│
│ - /api/apply     │ │ - Kanban  │ │ - Rescore 2x/day│
│ - /api/resume    │ │ - Search  │ │ - Resume sync   │
│ - /api/cover     │ │ - Stats   │ │ - Follow-up mgmt│
│ - /api/track     │ │ - Apply   │ │ - Report gen     │
│ - /api/insights  │ │ - Settings│ │                 │
└────────┬────────┘ └─────┬──────┘ └────────┬───────┘
         │                │                 │
         └────────┬───────┴─────────────────┘
                  ▼
         ┌────────────────┐
         │   SQLite DB     │
         │   (jobs.db)     │
         │                 │
         │ - jobs          │
         │ - applications  │
         │ - resumes       │
         │ - cover_letters │
         │ - outreach_log  │
         │ - interviews    │
         │ - companies     │
         └────────────────┘
```

### Data Flow

1. **Scraper** → fetches jobs → **Prefilter** (title/company/degree checks) → **DB insert**
2. **ML Scorer** → reads unscored jobs → **DeepSeek V4 Flash** → writes `fit_score` + `fit_reason`
3. **Resume Tailor** → picks top 10 jobs → generates tailored resume variants → stores paths
4. **Cover Letter Gen** → for top 5 jobs → generates cover letters → stores in DB
5. **Dashboard** → user views Top 50 → clicks "Apply" → opens URL / launches auto-apply
6. **Tracking** → user marks status → scheduler sets follow-ups → reminders fire
7. **Auto-Apply (v2)** → for configured jobs → browser automation submits application
8. **Interview Prep** → when interview is scheduled → generates prep packet

---

## ═══ PHASE PLAN ═══

### Phase 1: Foundation (Today)
- Initialize git repo at `~/projects/job-finder-engine/`
- Create project scaffold (FastAPI + React)
- Set up data models (jobs, applications, resumes, outreach_log)
- Implement basic CRUD API
- Create frontend skeleton

### Phase 2: Core Engine (Week 1-2)
- Migrate ML matcher (EnhancedMLMatcher from job-dashboard)
- Implement async scrapers (LinkedIn + Bright Data proxy)
- Wire prefilter + scoring pipeline
- Build dashboard UI (Top 50, filters, search)
- Implement application tracking (kanban + status updates)

### Phase 3: Apply Pipeline (Week 2-3)
- Resume tailoring engine (per-job variant generation)
- Cover letter generation
- Follow-up scheduler + notifications
- Application pipeline endpoints

### Phase 4: Intelligence (Week 3-4)
- Market intelligence (trends, salary analysis, hiring velocity)
- Warm lead detection (freshness + fit + degree-free)
- Interview preparation engine
- Weekly report generation

### Phase 5: Auto-Apply (Week 4-6)
- Browser automation integration (Browser-Use/Playwright)
- Auto-fill application forms
- Submission tracking + error recovery
- Rate limiting + anti-detect measures

---

## ═══ ACTION ITEMS ═══

1. **Liaison → Initialize git repo at `~/projects/job-finder-engine/`** — ✅ Doing now
2. **Liaison → Create project scaffold** (config, requirements, models, core app) — ✅ Doing now
3. **Liaison → Build core data models** (jobs, applications, resumes, outreach) — ✅ Doing now
4. **Liaison → Create ROUNDTABLE doc** — ✅ This file
5. **Liaison → Wire EnhancedMLMatcher from job-dashboard** — Phase 2
6. **Liaison → Create frontend skeleton** — Phase 1
7. **Liaison → Commit everything and push to GitHub** — ✅ Doing now
8. **Data-Analyst → Migrate and enhance ML scoring** — Phase 2
9. **DevOps-Engineer → Set up Agentic OS bridge preset** — Phase 1
10. **Creative-Director → Design SLOPSLAYER-compliant UI mockup** — Phase 1

---

## ═══ SOURCE FILES CONSULTED ═══

- `~/projects/web-apps/job-dashboard/app.py` — Flask routes, existing API surface
- `~/projects/web-apps/job-dashboard/models.py` — SQLAlchemy models
- `~/projects/web-apps/job-dashboard/config.py` — User profile config
- `~/projects/web-apps/job-dashboard/match_ml.py` — Existing ML matcher
- `~/projects/web-apps/job-dashboard/enhanced_match_ml.py` — Degree-aware matcher
- `~/projects/web-apps/job-dashboard/prefilter.py` — Job prefilter
- `~/projects/web-apps/job-dashboard/requirements.txt` — Dependencies
- `~/projects/agentic-os/app.py` — AGENT_PRESETS for bridge integration
- `~/projects/AGENTS.md` — Workspace project map
- `~/projects/web-apps/AGENTS.md` — Web apps sub-project details
