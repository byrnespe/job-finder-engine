"""Job Finder Engine — ML Matching Engine"""
import json
import time
import re
from typing import Optional
from sqlalchemy.orm import Session
from ..config import settings
from ..models import Job


class MLMatcher:
    """Scores job fit using DeepSeek V4 Flash via OpenRouter."""

    def __init__(self):
        self.api_key = settings.openrouter_api_key
        self.model = settings.openrouter_model
        self.base_url = settings.openrouter_base_url
        self.batch_size = settings.ml_batch_size

    def _build_prompt(self, jobs: list[dict]) -> str:
        """Build the LLM prompt for batch job scoring."""
        profile = f"""
Peter Byrnes — Job Candidate Profile:
- Target titles: {', '.join(settings.target_titles)}
- Skills: {', '.join(settings.skills)}
- Preferred locations: {', '.join(settings.preferred_locations)}
- Salary floor: ${settings.salary_floor}/year
- Has college degree: {settings.has_degree} (he does NOT have a degree — penalize jobs requiring one)
- Max commute: {settings.max_commute_miles} miles

Scoring rules:
- Score 0-100 how well this job fits Peter
- 90+: Perfect fit (skills + location + salary + no degree barrier)
- 75-89: Good fit (mostly matches, minor gaps)
- 50-74: Decent fit (some mismatch but worth considering)
- <50: Poor fit (major gaps)
- Penalize -20 for "Bachelor's required" or similar degree language
- Penalize -30 for "New Grad", "Graduate", "Recent Grad" in title
- Penalize -20 for Fortune 500, government, hospital, or major tech companies (likely degree gate)
- Penalize -25 for level II/III/IV in title (Analyst II, Engineer I, etc.)
- DO NOT penalize staffing/recruiting agencies
- BOOST +10 for remote-first companies
- BOOST +10 if title exactly matches target titles
"""
        job_lines = []
        for j in jobs:
            desc = j.get("description", "")[:1000] if j.get("description") else "No description"
            job_lines.append(
                f"ID {j['id']}: {j['title']} @ {j['company']} — {j['location']}\n"
                f"  Salary: ${j.get('salary_min', '?')} - ${j.get('salary_max', '?')}\n"
                f"  Description: {desc}\n"
            )
        jobs_text = "\n".join(job_lines)

        return f"""{profile}

Score the following jobs for fit. Return ONLY a JSON array of objects with:
{{"id": <job_id>, "fit_score": <0-100>, "fit_reason": "<brief reason like '87% — Python + React, remote, startup'>"}}

Jobs to score:
{jobs_text}"""

    def score_jobs(self, jobs: list[dict]) -> list[dict]:
        """Score a batch of jobs via OpenRouter."""
        if not self.api_key:
            return [{"id": j["id"], "fit_score": 0, "fit_reason": "No API key configured"} for j in jobs]

        prompt = self._build_prompt(jobs)
        
        for attempt in range(settings.ml_max_retries):
            try:
                import httpx
                resp = httpx.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.1,
                        "max_tokens": 2000,
                    },
                    timeout=60,
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                
                # Extract JSON array from response
                json_match = re.search(r'\[.*\]', content, re.DOTALL)
                if json_match:
                    results = json.loads(json_match.group())
                    return results
                return [{"id": j["id"], "fit_score": 50, "fit_reason": "Parse error"} for j in jobs]
            except Exception as e:
                if attempt < settings.ml_max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return [{"id": j["id"], "fit_score": 0, "fit_reason": f"Error: {str(e)[:50]}"} for j in jobs]


class EnhancedMLMatcher:
    """MLMatcher with post-processing degree penalties."""

    # Companies that are degree-gating — all require bachelor's at minimum
    DEGREE_GATE_COMPANIES = {
        # Fortune 500 & major enterprises
        "jpmorgan", "goldman sachs", "morgan stanley", "citi", "bank of america",
        "wells fargo", "capital one", "american express", "mastercard", "visa",
        "microsoft", "google", "amazon", "meta", "apple", "netflix",
        "ibm", "oracle", "salesforce", "adobe", "cisco", "dell", "hp",
        "intel", "nvidia", "qualcomm", "amd", "broadcom", "texas instruments",
        "unitedhealth", "johnson & johnson", "pfizer", "merck", "abbvie",
        "bristol myers squibb", "eli lilly", "amgen", "gilead", "moderna",
        "verizon", "at&t", "t-mobile", "comcast", "charter",
        "walmart", "target", "costco", "home depot", "lowes",
        "chevron", "exxon", "shell", "bp", "conocophillips",
        "boeing", "lockheed martin", "northrop grumman", "raytheon",
        "caterpillar", "deere", "3m", "honeywell", "ge", "united technologies",
        "procter & gamble", "coca-cola", "pepsico", "nestle", "unilever",
        "disney", "comcast", "netflix", "warner bros", "paramount",
        "ford", "gm", "tesla", "toyota", "honda",
        # Government & healthcare
        "city of new york", "nyc", "new york city", "ny state", "new york state",
        "mount sinai", "northwell", "nyu langone", "hospital", "medical center",
        "university", "college", "institute of technology",
        # Major tech
        "spotify", "notion", "lyft", "uber", "airbnb", "doordash", "instacart",
        "datadog", "snowflake", "databricks", "confluent", "elastic",
        "palantir", "crowdstrike", "okta", "twilio", "stripe", "square",
        "shopify", "robinhood", "coinbase", "stubhub", "seatgeek",
        "rokt", "dataminr", "buzzfeed", "vizio", "paramount",
    }

    # Staffing agencies — exempt from degree penalties
    STAFFING_AGENCIES = {
        "insight global", "kpg99", "teksystems", "robert half", "randstad",
        "adecco", "kelly services", "manpower", "aquent", "creative circle",
        "elliangse", "ellianse", "skillstorm", "fortray global", "compucom",
        "collabera", "cybercoders", "jobot", "ascendion", "beacon hill",
        "motion recruitment", "harnham", "the ladders", "ziprecruiter",
        "linkedin talent solutions", "dice", "monster",
    }

    # Title patterns indicating degree requirement
    DEGREE_TITLE_PATTERNS = [
        (r'(?i)\bnew\s*grad\b', -30),
        (r'(?i)\bgraduate\b', -30),
        (r'(?i)\brecent\s*grad\b', -30),
        (r'(?i)\b(?:analyst|engineer|developer)\s+(?:ii|iii|iv|sr|senior)\b', -25),
        (r'(?i)\b(?:researcher|scientist)\b', -30),
        (r'(?i)\bjunior\b', -15),
    ]

    def __init__(self):
        self.base_matcher = MLMatcher()

    def _apply_degree_penalties(self, job: dict, score: int) -> tuple[int, str]:
        """Apply post-processing degree penalties."""
        title = job.get("title", "")
        company = job.get("company", "").strip().lower()
        description = (job.get("description") or "").lower()
        original_score = score
        reasons = []

        # Staffing agency exemption
        if any(agency in company for agency in self.STAFFING_AGENCIES):
            return score, "staffing agency (exempt from degree check)"

        # Description says no degree required — full override
        if "no degree required" in description or "no degree needed" in description:
            return min(score + 10, 100), "description says no degree required (override)"

        # Title pattern penalties
        for pattern, penalty in self.DEGREE_TITLE_PATTERNS:
            if re.search(pattern, title):
                score -= penalty
                reasons.append(f"title penalty ({penalty})")

        # Large enterprise penalty
        for keyword in self.DEGREE_GATE_COMPANIES:
            if keyword in company:
                score -= 20
                reasons.append(f"enterprise penalty ({company[:30]})")
                break

        # Description says bachelor's required
        if re.search(r"bachelor'?s?\s+(?:degree\s+)?required|requires?\s+(?:a\s+)?bachelor", description):
            score -= 20
            reasons.append("description says bachelor required")

        # Description says "or equivalent experience" — partial reduction
        if "or equivalent experience" in description or "or equivalent combination" in description:
            score += 5  # partial restoration
            reasons.append("equivalent experience clause (+5)")

        return max(0, min(100, score)), "; ".join(reasons) if reasons else "no penalties"

    def score_jobs(self, jobs: list[dict]) -> list[dict]:
        """Score jobs with ML + post-processing degree adjustments."""
        # Step 1: ML scoring
        ml_results = self.base_matcher.score_jobs(jobs)
        
        # Step 2: Apply degree penalties
        job_map = {j["id"]: j for j in jobs}
        for result in ml_results:
            job = job_map.get(result["id"])
            if job:
                adjusted_score, penalty_reason = self._apply_degree_penalties(job, result["fit_score"])
                result["fit_score"] = adjusted_score
                if penalty_reason != "no penalties":
                    result["fit_reason"] += f" | {penalty_reason}"
        
        return ml_results


def score_all_jobs(db: Session, force: bool = False, limit: int = 100):
    """Score all unscored (or all, if force) jobs in the database."""
    query = db.query(Job)
    if not force:
        query = query.filter(Job.ml_scored == False)
    query = query.filter(Job.prefilter_passed == True)
    query = query.order_by(Job.fit_score.asc()).limit(limit)
    
    jobs = query.all()
    if not jobs:
        return {"scored": 0, "message": "No jobs to score"}

    matcher = EnhancedMLMatcher()
    scored = 0
    
    for i in range(0, len(jobs), matcher.base_matcher.batch_size):
        batch = jobs[i:i + matcher.base_matcher.batch_size]
        batch_data = [{
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "location": j.location,
            "description": j.description or "",
            "salary_min": j.salary_min or 0,
            "salary_max": j.salary_max or 0,
        } for j in batch]

        try:
            results = matcher.score_jobs(batch_data)
            for result in results:
                job = db.query(Job).filter(Job.id == result["id"]).first()
                if job:
                    job.fit_score = result.get("fit_score", 0)
                    job.fit_reason = result.get("fit_reason", "")
                    job.ml_scored = True
                    job.ml_engine = "openrouter_enhanced"
                    job.ml_scored_at = __import__("datetime").datetime.utcnow()
                    scored += 1
            db.commit()
        except Exception as e:
            print(f"  ⚠️ Batch scoring error: {e}")
            db.rollback()

    return {"scored": scored, "total": len(jobs)}
