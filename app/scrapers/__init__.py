"""Job Finder Engine — Async Job Scrapers"""
import re
import httpx
from datetime import datetime
from bs4 import BeautifulSoup
from typing import Optional

from .prefilter import check_job


class JobScraper:
    """Base class for job scrapers."""

    def __init__(self, proxy: str = ""):
        self.proxy = proxy
        client_kwargs = {"timeout": 30, "follow_redirects": True}
        self.client = httpx.AsyncClient(**client_kwargs)

    async def close(self):
        await self.client.aclose()


class LinkedInScraper(JobScraper):
    """Scrapes LinkedIn via their public guest API."""

    SEARCH_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

    async def search(
        self,
        keywords: str,
        location: str = "New York, NY",
        remote: bool = True,
        limit: int = 50,
    ) -> list[dict]:
        """Search LinkedIn jobs as a guest user."""
        jobs = []
        start = 0

        while len(jobs) < limit:
            params = {
                "keywords": keywords,
                "location": location,
                "start": start,
                "count": min(25, limit - len(jobs)),
            }
            if remote:
                params["f_WT"] = "2"

            try:
                resp = await self.client.get(self.SEARCH_URL, params=params)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "lxml")
                cards = soup.select("li")

                for card in cards:
                    title_el = card.select_one("h3")
                    company_el = card.select_one("h4 a")
                    location_el = card.select_one("span[class*='location']")
                    url_el = card.select_one("a")

                    if not title_el or not company_el:
                        continue

                    job = {
                        "title": title_el.text.strip(),
                        "company": company_el.text.strip() if company_el else "",
                        "location": location_el.text.strip() if location_el else location,
                        "url": url_el.get("href", "") if url_el else "",
                        "source": "linkedin",
                        "salary_min": None,
                        "salary_max": None,
                        "description": "",
                    }

                    if not any(j["url"] == job["url"] for j in jobs):
                        jobs.append(job)

                new_count = len(cards)
                if new_count == 0:
                    break
                start += 25

            except Exception as e:
                print(f"  LinkedIn scrape error: {e}")
                break

        return jobs[:limit]


class IndeedScraper(JobScraper):
    """Scrapes Indeed (requires proxy/Bright Data)."""

    SEARCH_URL = "https://www.indeed.com/jobs"

    async def search(
        self,
        query: str,
        location: str = "New York, NY",
        limit: int = 50,
    ) -> list[dict]:
        """Search Indeed jobs."""
        jobs = []
        start = 0

        while len(jobs) < limit:
            params = {"q": query, "l": location, "start": start}

            try:
                resp = await self.client.get(self.SEARCH_URL, params=params)
                if resp.status_code == 403:
                    print("  Indeed blocked (403) — needs Bright Data proxy")
                    break
                resp.raise_for_status()

                soup = BeautifulSoup(resp.text, "lxml")
                cards = soup.select("[class*='job_seen_beacon']")

                for card in cards:
                    title_el = card.select_one("h2 a")
                    company_el = card.select_one("[class*='companyName']")
                    location_el = card.select_one("[class*='companyLocation']")
                    salary_el = card.select_one("[class*='salary']")

                    if not title_el:
                        continue

                    salary_min, salary_max = None, None
                    if salary_el:
                        salary_text = salary_el.text.strip()
                        nums = re.findall(r'\$?([\d,]+)', salary_text.replace(",", ""))
                        if len(nums) >= 2:
                            salary_min = int(nums[0])
                            salary_max = int(nums[1])

                    href = str(title_el.get("href", "") or "")
                    job = {
                        "title": title_el.text.strip(),
                        "company": company_el.text.strip() if company_el else "",
                        "location": location_el.text.strip() if location_el else location,
                        "url": "https://www.indeed.com" + href,
                        "source": "indeed",
                        "salary_min": salary_min,
                        "salary_max": salary_max,
                        "description": "",
                    }

                    if not any(j["url"] == job["url"] for j in jobs):
                        jobs.append(job)

                start += 10

            except Exception as e:
                print(f"  Indeed scrape error: {e}")
                break

        return jobs[:limit]


async def scrape_all_sources(
    keywords: list[str],
    location: str = "New York, NY",
    limit_per_source: int = 50,
    proxy: str = "",
) -> list[dict]:
    """Scrape all available job sources."""
    all_jobs = []
    seen_urls = set()

    for keyword in keywords:
        linkedin = LinkedInScraper(proxy=proxy)
        try:
            li_jobs = await linkedin.search(keyword, location, limit=limit_per_source)
            for job in li_jobs:
                if job["url"] not in seen_urls:
                    seen_urls.add(job["url"])
                    all_jobs.append(job)
        finally:
            await linkedin.close()

        indeed = IndeedScraper(proxy=proxy)
        try:
            ind_jobs = await indeed.search(keyword, location, limit=limit_per_source)
            for job in ind_jobs:
                if job["url"] not in seen_urls:
                    seen_urls.add(job["url"])
                    all_jobs.append(job)
        finally:
            await indeed.close()

    return all_jobs
