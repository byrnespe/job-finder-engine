"""Job Finder Engine — Data Models"""
import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Text, DateTime, Date, ForeignKey
)
from sqlalchemy.orm import relationship
from ..database import Base


class Job(Base):
    """A job listing scraped from any source."""
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False, index=True)
    company = Column(String(255), nullable=False, index=True)
    location = Column(String(255), nullable=False)
    url = Column(String(1024), nullable=False, unique=True)
    description = Column(Text, default="")
    salary_min = Column(Integer, nullable=True)
    salary_max = Column(Integer, nullable=True)
    salary_currency = Column(String(3), default="USD")
    source = Column(String(128), nullable=False, index=True)
    posted_date = Column(DateTime, nullable=True)

    # Prefilter
    prefilter_passed = Column(Boolean, default=True)
    filter_reason = Column(String(255), default="")
    agency_posted = Column(Boolean, default=False)

    # ML scoring
    fit_score = Column(Float, default=0.0)
    fit_reason = Column(String(500), default="")
    ml_scored = Column(Boolean, default=False)
    ml_engine = Column(String(64), default="none")
    ml_scored_at = Column(DateTime, nullable=True)

    # Legacy scoring (fallback)
    composite_score = Column(Float, default=0.0)
    title_score = Column(Float, nullable=True)
    skills_score = Column(Float, nullable=True)
    salary_score = Column(Float, nullable=True)
    location_score = Column(Float, nullable=True)
    attainability = Column(String(32), default="medium")

    # Resume tailoring
    resume_ready = Column(Boolean, default=False)
    tailor_path = Column(String(500), default="")
    tailored_at = Column(DateTime, nullable=True)
    cover_letter_path = Column(String(500), default="")

    # Application tracking (via application relationship)
    applied = Column(Boolean, default=False)
    notes = Column(Text, default="")

    # Metadata
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationship — one job has one application (via Application.job_id)
    application = relationship("Application", back_populates="job", uselist=False)


class Application(Base):
    """Tracks the application lifecycle for each job."""
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, unique=True)

    # Status pipeline: wishlist -> applied -> phone_screen -> interview -> offer -> reject
    status = Column(String(32), default="wishlist", index=True)
    status_updated = Column(DateTime, default=datetime.datetime.utcnow)

    # Application details
    applied_at = Column(DateTime, nullable=True)
    applied_via = Column(String(64), default="manual")  # manual, auto, linkedin, etc.
    cover_letter_used = Column(Boolean, default=False)
    resume_path = Column(String(500), default="")

    # Follow-up tracking
    last_follow_up = Column(DateTime, nullable=True)
    next_follow_up = Column(DateTime, nullable=True)
    follow_up_count = Column(Integer, default=0)

    # Interview tracking
    interview_date = Column(DateTime, nullable=True)
    interview_type = Column(String(64), default="")  # phone, video, onsite
    interview_notes = Column(Text, default="")

    # Outcome
    offer_details = Column(Text, default="")
    rejection_reason = Column(String(500), default="")
    notes = Column(Text, default="")

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Relationship
    job = relationship("Job", back_populates="application")
    outreach = relationship("OutreachLog", back_populates="application", cascade="all, delete-orphan")


class OutreachLog(Base):
    """Track all recruiter/company interactions."""
    __tablename__ = "outreach_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=True)
    company = Column(String(255), nullable=False)

    contact_name = Column(String(255), default="")
    contact_role = Column(String(255), default="")
    channel = Column(String(64), default="")  # linkedin, email, phone, referall, etc.
    direction = Column(String(16), default="outbound")  # inbound, outbound
    message = Column(Text, default="")
    response = Column(Text, default="")

    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    application = relationship("Application", back_populates="outreach")


class Resume(Base):
    """Store resume variants."""
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    target_role = Column(String(255), default="")
    target_company = Column(String(255), default="")
    content = Column(Text, nullable=False)
    is_master = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class CoverLetter(Base):
    """Store generated cover letters."""
    __tablename__ = "cover_letters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=True)
    company = Column(String(255))
    role = Column(String(255))
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class Company(Base):
    """Company intelligence database."""
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    website = Column(String(1024), default="")
    industry = Column(String(128), default="")
    size = Column(String(64), default="")  # startup, mid, enterprise
    requires_degree = Column(String(32), default="unknown")  # yes, no, unknown
    is_staffing_agency = Column(Boolean, default=False)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class MarketInsight(Base):
    """Market intelligence — trends, salary data, hiring velocity."""
    __tablename__ = "market_insights"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(Date, nullable=False, index=True)
    source = Column(String(64), nullable=False)
    metric = Column(String(128), nullable=False)  # total_jobs, avg_salary, top_company, etc.
    value = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
