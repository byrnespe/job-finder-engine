"""Job Finder Engine — Resume & Cover Letter API"""
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Resume, CoverLetter

router = APIRouter(tags=["resume"])


@router.get("/resumes")
async def list_resumes(db: Session = Depends(get_db)):
    """List all resume variants."""
    resumes = db.query(Resume).order_by(Resume.is_master.desc()).all()
    return {
        "items": [{
            "id": r.id,
            "name": r.name,
            "target_role": r.target_role,
            "target_company": r.target_company,
            "is_master": r.is_master,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        } for r in resumes]
    }


@router.get("/resumes/{resume_id}")
async def get_resume(resume_id: int, db: Session = Depends(get_db)):
    """Get full resume content."""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return {
        "id": resume.id,
        "name": resume.name,
        "target_role": resume.target_role,
        "target_company": resume.target_company,
        "content": resume.content,
        "is_master": resume.is_master,
    }


@router.get("/cover-letters")
async def list_cover_letters(db: Session = Depends(get_db)):
    """List all generated cover letters."""
    letters = db.query(CoverLetter).order_by(CoverLetter.created_at.desc()).limit(50).all()
    return {
        "items": [{
            "id": l.id,
            "company": l.company,
            "role": l.role,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        } for l in letters]
    }
