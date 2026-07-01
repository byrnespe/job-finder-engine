"""Job Finder Engine — Resume Tailoring Module"""
from ..config import settings


def generate_tailored_resume(
    master_resume: str,
    job_title: str,
    company: str,
    job_description: str,
) -> str:
    """Generate a tailored resume variant for a specific job using LLM."""
    # Placeholder — will use OpenRouter LLM in Phase 2
    return f"""# {master_resume.split(chr(10))[0] if chr(10) in master_resume else 'Resume'}

Tailored for: {job_title} @ {company}

{master_resume}

--- 
Note: Full LLM-based tailoring coming in Phase 2.
"""


def generate_cover_letter(
    resume_content: str,
    job_title: str,
    company: str,
    job_description: str,
) -> str:
    """Generate a cover letter for a specific job."""
    return f"""Dear Hiring Manager at {company},

I am writing to express my strong interest in the {job_title} position. 
With my background in software engineering and data analysis, I am confident 
I would be a valuable addition to your team.

[Full LLM-generated cover letter coming in Phase 2.]

Best regards,
Peter Byrnes
"""
