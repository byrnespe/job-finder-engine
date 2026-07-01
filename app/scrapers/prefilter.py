"""Job Finder Engine — Job Prefilter"""
import re
from ..config import settings

# Companies to always exclude
BLACKLISTED_COMPANIES = {
    "robert half", "randstad", "kelly services", "manpower",
}

# Staffing/recruiting agency indicators
AGENCY_INDICATORS = [
    "staffing", "recruiting", "recruitment", "consulting group",
    "workforce solutions", "talent solutions", "placement",
    "on behalf of", "our client seeks", "partnering with",
]

# Senior titles to exclude
SENIOR_TITLES = [
    "principal", "chief", "director", "vp", "vice president",
    "head of", "lead architect", "staff engineer", "fellow",
    "cto", "cfo", "ceo", "coo", "senior vice president",
]


def check_job(job: dict) -> tuple[bool, str]:
    """Check if a job should pass the prefilter.
    
    Returns:
        (passes: bool, reason: str)
    """
    title = job.get("title", "")
    company = job.get("company", "").strip().lower()
    description = (job.get("description") or "").lower()
    salary_min = job.get("salary_min") or 0

    # Check blacklisted companies
    for bc in BLACKLISTED_COMPANIES:
        if bc in company:
            return False, f"blacklisted company ({company})"

    # Check senior titles
    for st in SENIOR_TITLES:
        if st in title.lower():
            return False, f"senior title ({st})"

    # Check salary floor
    if salary_min and salary_min < settings.salary_floor:
        return False, f"salary below floor (${salary_min})"

    # Check for crypto/NFT/web3
    crypto_terms = ["crypto", "nft", "web3", "blockchain", "defi", "bitcoin", "ethereum"]
    for term in crypto_terms:
        if term in title.lower() or term in description:
            return False, f"crypto/web3 content ({term})"

    # Agency detection
    is_agency = False
    for indicator in AGENCY_INDICATORS:
        if indicator in company or indicator in description:
            is_agency = True
            break

    if is_agency:
        return True, "agency-posted"
    
    return True, "direct-to-company"
