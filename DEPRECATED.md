# DEPRECATED — superseded by the Job Engine (2026-07-02)

This project (`job-finder-engine`, FastAPI :5002) is **retired**. It never got
past ~60% Phase-1 scaffolding: empty frontend, stubbed resume tailoring, and
scoring that returned 0.0 for every job because no OpenRouter key was ever
configured.

**Its good ideas were folded into the unified Job Engine**, which lives in the
running dashboard and adds the capability this project only planned:
on-demand natural-language web search.

## Use this instead

```bash
cd ~/projects/web-apps/job-dashboard
.venv/bin/python -m job_engine.cli "find me a job at Mazda Corporate"
# or the dashboard UI → 🔎 Search tab at http://localhost:5000
```

What carried over / improved:
- Clean data model → the dashboard's `Job` model + `job_engine` package.
- Role-agnostic fit scoring (Claude, not the dead OpenRouter path).
- Real search: LinkedIn guest API + Perplexity live web (reaches the boards
  that 403 the old scrapers) + Bright Data adapter for blocked sources.
- Hard constraints in code: ≥$70k; remote or ≤10 mi of Asbury Park.
- Draft-only application pipeline with a human approve-to-send gate.

Nothing here is maintained. Kept only for reference. Do not run :5002.
