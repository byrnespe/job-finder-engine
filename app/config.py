"""Job Finder Engine — Configuration"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    app_name: str = "Job Finder Engine"
    app_version: str = "1.0.0"
    debug: bool = False
    port: int = 5002
    
    # Database
    database_url: str = "sqlite:///./data/jobs.db"
    
    # OpenRouter / LLM
    openrouter_api_key: str = ""
    openrouter_model: str = "deepseek/deepseek-v4-flash"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    ml_batch_size: int = 10
    ml_max_retries: int = 3
    
    # User profile
    target_titles: list[str] = [
        "Software Engineer", "Data Analyst", "Data Scientist",
        "Full Stack Developer", "Backend Engineer", "Python Developer",
        "Solutions Engineer", "Business Analyst", "Systems Engineer"
    ]
    skills: list[str] = [
        "Python", "SQL", "JavaScript", "TypeScript", "React",
        "FastAPI", "Flask", "Docker", "Git", "Linux",
        "Data Analysis", "Machine Learning", "Automation",
        "API Development", "Cloud Computing"
    ]
    preferred_locations: list[str] = [
        "New York, NY", "Remote", "Jersey City, NJ",
        "Hoboken, NJ", "Brooklyn, NY", "Manhattan, NY"
    ]
    salary_floor: int = 65000
    has_degree: bool = False
    max_commute_miles: int = 60
    
    # Proximity — locations within ~40 min of Asbury Park
    nearby_locations: list[str] = [
        "Hazlet, NJ", "Holmdel, NJ", "Woodbridge, NJ", "Rahway, NJ",
    ]
    remote_keywords: list[str] = ["Remote", "remote", "REMOTE", "Hybrid", "hybrid", "Telecommute"]

    # Scraping
    brightdata_proxy: str = ""
    linkedin_cookie: str = ""
    scrape_interval_hours: int = 12
    max_jobs_per_scrape: int = 200
    
    # Apply pipeline
    max_applications_per_day: int = 10
    auto_apply_enabled: bool = False
    follow_up_days: list[int] = [3, 7, 14]  # days after application
    
    # Resume
    master_resume_path: str = "resumes/master_resume.md"
    tailored_dir: str = "resumes/tailored/"
    cover_letter_dir: str = "resumes/cover_letters/"
    
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
