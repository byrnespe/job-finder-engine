"""Job Finder Engine — Stats & Insights API"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..database import get_db
from ..models import Job, Application

router = APIRouter(tags=["stats"])


@router.get("/stats")
async def dashboard_stats(db: Session = Depends(get_db)):
    """Aggregate dashboard statistics."""
    total_jobs = db.query(Job).count()
    ml_scored = db.query(Job).filter(Job.ml_scored == True).count()
    total_applied = db.query(Application).count()

    # Score brackets
    high_fit = db.query(Job).filter(Job.fit_score >= 85).count()
    medium_fit = db.query(Job).filter(Job.fit_score >= 70, Job.fit_score < 85).count()
    low_fit = db.query(Job).filter(Job.fit_score > 0, Job.fit_score < 70).count()
    unscored = db.query(Job).filter(Job.fit_score == 0).count()

    # Sources
    sources = db.query(Job.source, func.count()).group_by(Job.source).all()
    source_counts = {s: c for s, c in sources}

    # Top companies by count
    top_companies = db.query(Job.company, func.count().label("cnt")) \
        .group_by(Job.company).order_by(func.count().desc()).limit(10).all()

    # Application pipeline
    pipeline = {}
    for row in db.query(Application.status, func.count()).group_by(Application.status).all():
        pipeline[row[0]] = row[1]

    return {
        "total_jobs": total_jobs,
        "ml_scored": ml_scored,
        "total_applied": total_applied,
        "score_distribution": {
            "high_85plus": high_fit,
            "medium_70_84": medium_fit,
            "low_1_69": low_fit,
            "unscored": unscored,
        },
        "sources": source_counts,
        "top_companies": [{"name": c[0], "count": c[1]} for c in top_companies],
        "pipeline": pipeline,
    }
