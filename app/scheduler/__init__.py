"""Job Finder Engine — Scheduler"""
from apscheduler.schedulers.background import BackgroundScheduler
from ..config import settings

scheduler = BackgroundScheduler()


def scrape_and_score():
    """Scheduled task: scrape all sources + ML score new jobs."""
    import asyncio
    from ..database import SessionLocal
    from ..scrapers import scrape_all_sources, prefilter
    from ..models import Job
    from ..ml import score_all_jobs
    from datetime import datetime

    db = SessionLocal()

    try:
        print(f"  🔄 [{datetime.utcnow().isoformat()}] Starting scheduled scrape...")

        # Run async scrape in sync context
        jobs = asyncio.run(scrape_all_sources(
            keywords=settings.target_titles[:3],
            location=settings.preferred_locations[0],
            limit_per_source=settings.max_jobs_per_scrape,
        ))
        print(f"  📥 Scraped {len(jobs)} jobs")

        # Prefilter + insert
        inserted = 0
        for job_data in jobs:
            passes, reason = prefilter.check_job(job_data)
            existing = db.query(Job).filter(Job.url == job_data["url"]).first()
            if existing:
                continue

            job = Job(
                title=job_data["title"],
                company=job_data["company"],
                location=job_data["location"],
                url=job_data["url"],
                description=job_data.get("description", ""),
                salary_min=job_data.get("salary_min"),
                salary_max=job_data.get("salary_max"),
                source=job_data.get("source", "linkedin"),
                prefilter_passed=passes,
                filter_reason=reason,
                agency_posted="agency" in reason,
            )
            db.add(job)
            inserted += 1

        db.commit()
        print(f"  ✅ Inserted {inserted} new jobs")

        # ML score the new unscored jobs
        if inserted > 0:
            result = score_all_jobs(db, force=False, limit=100)
            print(f"  🧠 Scored {result['scored']} jobs via ML")

    except Exception as e:
        print(f"  ❌ Scheduled scrape error: {e}")
    finally:
        db.close()


def setup_scheduler():
    """Configure scheduled jobs."""
    # Scrape and score every 12 hours
    scheduler.add_job(
        scrape_and_score,
        "interval",
        hours=settings.scrape_interval_hours,
        id="scrape_and_score",
        replace_existing=True,
    )
    
    # Also run at startup
    scheduler.add_job(
        scrape_and_score,
        "date",  # Run once on next trigger
        id="startup_scrape",
        replace_existing=True,
    )


# Set up jobs when module is imported
setup_scheduler()
