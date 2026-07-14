from __future__ import annotations

import hashlib
import json
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from career_matcher.exceptions import JobDiscoveryError
from career_matcher.models import JobDetails, JobSummary, ScrapeContext
from career_matcher.scraping.text_cleaner import clean_html, extract_sections
from career_matcher.scraping.url_utils import normalize_url

from .base import CareerSiteAdapter

JOB_PATH = re.compile(
    r"/(?:job|jobs|position|positions|opening|openings|requisition|req)(?:/|[-_])",
    re.I,
)
BAD = re.compile(
    r"privacy|cookie|login|talent|signup|benefits|facebook|linkedin|instagram|"
    r"recruitment[- ]fraud|notice[- ]on[- ]recruitment|openings in|openings at",
    re.I,
)


class GenericHTMLAdapter(CareerSiteAdapter):
    name = "Generic HTML"

    def supports(self, context: ScrapeContext) -> bool:
        return True

    def _summary(self, data: dict, base: str) -> JobSummary | None:
        url = data.get("url") or data.get("sameAs")
        title = data.get("title") or data.get("name")
        if not url or not title:
            return None
        location = data.get("jobLocation")
        if isinstance(location, list): location = location[0] if location else None
        if isinstance(location, dict):
            address = location.get("address", location)
            if isinstance(address, dict): location = ", ".join(str(address.get(x, "")) for x in ("addressLocality", "addressRegion", "addressCountry") if address.get(x))
        absolute = normalize_url(str(url), base)
        return JobSummary(id=str(data.get("identifier", {}).get("value", "")) or hashlib.sha1(absolute.encode()).hexdigest()[:16], title=str(title), url=absolute, location=str(location) if location else None, posted_date=data.get("datePosted"), company=(data.get("hiringOrganization") or {}).get("name") if isinstance(data.get("hiringOrganization"), dict) else None, source_adapter=self.name)

    def discover_jobs(self, context: ScrapeContext) -> list[JobSummary]:
        html = context.html or self.client.request("GET", context.url).text
        soup = BeautifulSoup(html, "lxml")
        jobs: list[JobSummary] = []
        for script in soup.select('script[type="application/ld+json"]'):
            try:
                payload = json.loads(script.string or "{}")
                nodes = payload.get("@graph", [payload]) if isinstance(payload, dict) else payload
                if isinstance(nodes, dict): nodes = [nodes]
                for node in nodes or []:
                    if isinstance(node, dict) and (node.get("@type") == "JobPosting" or "jobLocation" in node):
                        if item := self._summary(node, context.url): jobs.append(item)
            except (json.JSONDecodeError, TypeError):
                context.diagnostics.setdefault("warnings", []).append("Invalid JSON-LD ignored")
        for anchor in soup.find_all("a", href=True):
            href = urljoin(context.url, anchor["href"])
            title = " ".join(anchor.stripped_strings)
            if title and JOB_PATH.search(urlsplit(href).path) and not BAD.search(href + title):
                normalized = normalize_url(href)
                jobs.append(JobSummary(id=hashlib.sha1(normalized.encode()).hexdigest()[:16], title=title[:300], url=normalized, source_adapter=self.name))
        unique = {job.url: job for job in jobs}
        context.diagnostics["duplicates_removed"] = len(jobs) - len(unique)
        result = list(unique.values())[: context.max_jobs]
        if not result: raise JobDiscoveryError("The careers page loaded, but no job postings were discovered.")
        return result

    def fetch_job_details(self, job: JobSummary, context: ScrapeContext) -> JobDetails:
        response = self.client.request("GET", job.url)
        text = clean_html(response.text)
        sections = extract_sections(text)
        return JobDetails(**job.model_dump(), description_text=text, responsibilities_text=sections.get("responsibilities"), qualifications_text=sections.get("qualifications"), preferred_qualifications_text=sections.get("preferred"))
