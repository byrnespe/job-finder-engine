"""Job Finder Engine — Jobs API"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional
from ..database import get_db
from ..models import Job

router = APIRouter(tags=["jobs"])


@router.get("/jobs")
async def list_jobs(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    sort_by: str = Query("fit_score", pattern="^(fit_score|composite_score|created_at|posted_date|company|title)$"),
    sort_dir: str = Query("desc", pattern="^(asc|desc)$"),
    min_score: Optional[float] = Query(None, ge=0, le=100),
    max_score: Optional[float] = Query(None, ge=0, le=100),
    status: Optional[str] = Query(None, pattern="^(all|applied|unapplied|wishlist)$"),
    source: Optional[str] = None,
    company: Optional[str] = None,
    title: Optional[str] = None,
    search: Optional[str] = None,
    proximity: Optional[str] = Query(None, pattern="^(nearby|remote|all)$"),
    db: Session = Depends(get_db),
):
    """List jobs with filtering, sorting, and pagination."""
    query = db.query(Job)

    # Filters
    if min_score is not None:
        query = query.filter(Job.fit_score >= min_score)
    if max_score is not None:
        query = query.filter(Job.fit_score <= max_score)
    if source:
        query = query.filter(Job.source == source)
    if company:
        query = query.filter(Job.company.ilike(f"%{company}%"))
    if title:
        query = query.filter(Job.title.ilike(f"%{title}%"))
    if search:
        query = query.filter(
            Job.title.ilike(f"%{search}%") | Job.company.ilike(f"%{search}%")
        )
    # Proximity filter
    from ..config import settings
    if proximity == "nearby":
        query = query.filter(Job.location.in_(settings.nearby_locations))
    elif proximity == "remote":
        import sqlalchemy as sa
        remote_conditions = [Job.location.ilike(f"%{kw}%") for kw in settings.remote_keywords]
        query = query.filter(sa.or_(*remote_conditions))
    if status == "applied":
        query = query.filter(Job.applied == True)
    elif status == "unapplied":
        query = query.filter(Job.applied == False)
    elif status == "wishlist":
        query = query.filter(Job.application == None)

    # Sorting
    sort_col = getattr(Job, sort_by, Job.fit_score)
    order = desc(sort_col) if sort_dir == "desc" else sort_col.asc()
    query = query.order_by(order)

    # Pagination
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()

    return {
        "items": [{
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "location": j.location,
            "url": j.url,
            "description": j.description[:500] if j.description else "",
            "salary_min": j.salary_min,
            "salary_max": j.salary_max,
            "source": j.source,
            "fit_score": j.fit_score,
            "fit_reason": j.fit_reason,
            "ml_scored": j.ml_scored,
            "applied": j.applied,
            "has_application": j.application is not None,
            "agency_posted": j.agency_posted,
            "prefilter_passed": j.prefilter_passed,
            "posted_date": j.posted_date.isoformat() if j.posted_date else None,
            "created_at": j.created_at.isoformat() if j.created_at else None,
        } for j in items],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page,
    }


@router.get("/jobs/{job_id}")
async def get_job(job_id: int, db: Session = Depends(get_db)):
    """Get a single job with full details."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "url": job.url,
        "description": job.description,
        "salary_min": job.salary_min,
        "salary_max": job.salary_max,
        "source": job.source,
        "fit_score": job.fit_score,
        "fit_reason": job.fit_reason,
        "ml_scored": job.ml_scored,
        "ml_engine": job.ml_engine,
        "applied": job.applied,
        "has_application": job.application is not None,
        "agency_posted": job.agency_posted,
        "prefilter_passed": job.prefilter_passed,
        "filter_reason": job.filter_reason,
        "resume_ready": job.resume_ready,
        "cover_letter_path": job.cover_letter_path,
        "posted_date": job.posted_date.isoformat() if job.posted_date else None,
        "notes": job.notes,
    }


@router.patch("/jobs/{job_id}")
async def update_job(job_id: int, data: dict, db: Session = Depends(get_db)):
    """Update job fields (notes, applied status, etc.)."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    for key, value in data.items():
        if hasattr(job, key):
            setattr(job, key, value)
    db.commit()
    db.refresh(job)
    return {"status": "updated", "id": job.id}
