"""Job Finder Engine — Applications API (Lifecycle Tracking)"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from ..database import get_db
from ..models import Job, Application, OutreachLog

router = APIRouter(tags=["applications"])


def _serialize_app(app):
    return {
        "id": app.id,
        "job_id": app.job_id,
        "status": app.status,
        "applied_at": app.applied_at.isoformat() if app.applied_at else None,
        "next_follow_up": app.next_follow_up.isoformat() if app.next_follow_up else None,
        "follow_up_count": app.follow_up_count,
        "interview_date": app.interview_date.isoformat() if app.interview_date else None,
        "interview_type": app.interview_type,
        "interview_notes": app.interview_notes,
        "offer_details": app.offer_details,
        "notes": app.notes,
        "created_at": app.created_at.isoformat() if app.created_at else None,
        "updated_at": app.updated_at.isoformat() if app.updated_at else None,
    }


@router.get("/applications")
async def list_applications(
    status: str = None, db: Session = Depends(get_db)
):
    """List all applications, optionally filtered by status."""
    query = db.query(Application)
    if status:
        query = query.filter(Application.status == status)
    apps = query.order_by(Application.updated_at.desc()).all()
    return {
        "items": [_serialize_app(a) for a in apps],
        "total": len(apps),
    }


@router.get("/applications/stats")
async def application_stats(db: Session = Depends(get_db)):
    """Get application pipeline stats (kanban counts)."""
    total = db.query(Application).count()
    status_counts = {}
    for row in db.query(Application.status, Application).all():
        status_counts[row[0]] = status_counts.get(row[0], 0) + 1
    # Actually do proper group-by
    from sqlalchemy import func
    counts = db.query(Application.status, func.count()).group_by(Application.status).all()
    status_counts = {s: c for s, c in counts}
    
    # Follow-ups due today
    today = datetime.utcnow().date()
    follow_ups_due = db.query(Application).filter(
        Application.next_follow_up <= datetime.utcnow()
    ).count()

    return {
        "total": total,
        "by_status": status_counts,
        "follow_ups_due": follow_ups_due,
        "pipeline": {
            "wishlist": status_counts.get("wishlist", 0),
            "applied": status_counts.get("applied", 0),
            "phone_screen": status_counts.get("phone_screen", 0),
            "interview": status_counts.get("interview", 0),
            "offer": status_counts.get("offer", 0),
            "reject": status_counts.get("reject", 0),
        }
    }


@router.post("/applications")
async def create_application(data: dict, db: Session = Depends(get_db)):
    """Create a new application for a job."""
    job_id = data.get("job_id")
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.application:
        raise HTTPException(status_code=400, detail="Job already has an application")

    app = Application(
        job_id=job_id,
        status="applied",
        applied_at=datetime.utcnow(),
        applied_via=data.get("applied_via", "manual"),
        next_follow_up=datetime.utcnow() + timedelta(days=3),
    )
    db.add(app)
    db.flush()

    # Update job
    job.applied = True

    db.commit()
    db.refresh(app)
    return _serialize_app(app)


@router.patch("/applications/{app_id}")
async def update_application(app_id: int, data: dict, db: Session = Depends(get_db)):
    """Update application status or details."""
    app = db.query(Application).filter(Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    allowed_fields = {
        "status", "interview_date", "interview_type", "interview_notes",
        "offer_details", "rejection_reason", "notes",
    }
    for key, value in data.items():
        if key in allowed_fields:
            setattr(app, key, value)

    # If status changed, update the timestamp
    app.status_updated = datetime.utcnow()

    # If marking as applied, set applied_at if not set
    if data.get("status") == "applied" and not app.applied_at:
        app.applied_at = datetime.utcnow()

    # Auto-set next follow-up when status changes
    if data.get("status") in ("applied", "phone_screen"):
        if not app.next_follow_up:
            app.next_follow_up = datetime.utcnow() + timedelta(days=3)

    db.commit()
    db.refresh(app)
    return _serialize_app(app)


@router.post("/applications/{app_id}/follow-up")
async def record_follow_up(app_id: int, data: dict, db: Session = Depends(get_db)):
    """Record a follow-up interaction."""
    app = db.query(Application).filter(Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    outreach = OutreachLog(
        application_id=app_id,
        company=data.get("company", ""),
        contact_name=data.get("contact_name", ""),
        contact_role=data.get("contact_role", ""),
        channel=data.get("channel", ""),
        direction="outbound",
        message=data.get("message", ""),
        response=data.get("response", ""),
    )
    db.add(outreach)

    app.follow_up_count = (app.follow_up_count or 0) + 1
    app.last_follow_up = datetime.utcnow()
    app.next_follow_up = datetime.utcnow() + timedelta(days=7)

    db.commit()
    return {"status": "follow_up_recorded", "outreach_id": outreach.id}
