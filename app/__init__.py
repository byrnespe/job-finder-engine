"""Job Finder Engine — Main Application Entry"""
import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from pathlib import Path
from fastapi.responses import FileResponse
from .config import settings
from .database import init_db

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Serve the dashboard at /
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
dashboard_path = STATIC_DIR / "dashboard.html"

@app.get("/")
async def dashboard():
    return FileResponse(str(dashboard_path))

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    """Initialize database and scheduler on startup."""
    init_db()
    from .scheduler import scheduler
    scheduler.start()
    print(f"  🚀 {settings.app_name} v{settings.app_version} running on :{settings.port}")
    print(f"  📖 Docs at http://localhost:{settings.port}/api/docs")


@app.on_event("shutdown")
async def shutdown():
    """Shutdown scheduler gracefully."""
    from .scheduler import scheduler
    scheduler.shutdown()


# Health check
@app.get("/api/health")
async def health():
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version}


# Register API routes
from .api.jobs import router as jobs_router
from .api.applications import router as applications_router
from .api.resume import router as resume_router
from .api.stats import router as stats_router

app.include_router(jobs_router, prefix="/api")
app.include_router(applications_router, prefix="/api")
app.include_router(resume_router, prefix="/api")
app.include_router(stats_router, prefix="/api")
