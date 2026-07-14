import re
from urllib.parse import urlsplit

from career_matcher.models import JobDetails, JobSummary
from career_matcher.scraping.text_cleaner import clean_html

from .base import CareerSiteAdapter
from .detector import detect_greenhouse


class GreenhouseAdapter(CareerSiteAdapter):
    name = "Greenhouse"
    def supports(self, context): return detect_greenhouse(context.url, context.html)
    def _token(self, context):
        parts = [p for p in urlsplit(context.url).path.split("/") if p]
        patterns = (
            r"boards-api\.greenhouse\.io/v1/boards/([^/\"']+)",
            r"data-board-id=[\"']([^\"']+)",
            r"\bboard\s*:\s*[\"']([^\"']+)[\"']",
        )
        for pattern in patterns:
            if match := re.search(pattern, context.html, re.I):
                return match.group(1)
        return parts[0] if parts else ""
    def discover_jobs(self, context):
        token = self._token(context)
        data = self.client.request("GET", f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true").json()
        return [JobSummary(id=str(x["id"]), title=x["title"], url=x["absolute_url"], location=(x.get("location") or {}).get("name"), department=", ".join(d["name"] for d in x.get("departments", [])), source_adapter=self.name) for x in data.get("jobs", [])[:context.max_jobs]]
    def fetch_job_details(self, job, context):
        data = self.client.request("GET", f"https://boards-api.greenhouse.io/v1/boards/{self._token(context)}/jobs/{job.id}").json()
        return JobDetails(**job.model_dump(), description_text=clean_html(data.get("content", "")))
