from __future__ import annotations

import re
from urllib.parse import quote, urljoin, urlsplit

from career_matcher.exceptions import JobDiscoveryError
from career_matcher.models import JobDetails, JobSummary, ScrapeContext
from career_matcher.scraping.text_cleaner import clean_html, extract_sections

from .base import CareerSiteAdapter
from .detector import detect_workday


class WorkdayAdapter(CareerSiteAdapter):
    name = "Workday"

    def supports(self, context: ScrapeContext) -> bool:
        return detect_workday(context.url, context.html)

    @staticmethod
    def endpoint_from_url(url: str, html: str = "") -> tuple[str, str, str] | None:
        parts = urlsplit(url)
        bits = [x for x in parts.path.split("/") if x]
        tenant = (parts.hostname or "").split(".")[0]
        site_index = 1 if bits and re.fullmatch(r"[a-z]{2}-[A-Z]{2}", bits[0]) else 0
        site = bits[site_index] if len(bits) > site_index else "External"
        match = re.search(r'/wday/cxs/([^/]+)/([^/]+)/jobs', html)
        if match: tenant, site = match.groups()
        if not tenant or not site: return None
        return f"{parts.scheme}://{parts.netloc}/wday/cxs/{tenant}/{site}/jobs", tenant, site

    def discover_jobs(self, context: ScrapeContext) -> list[JobSummary]:
        if not context.html:
            landing = self.client.request("GET", context.url)
            context.html = landing.text
            context.diagnostics["final_url"] = str(landing.url)
        endpoint = self.endpoint_from_url(context.url, context.html)
        if not endpoint: raise JobDiscoveryError("Could not identify this Workday tenant and career site.")
        api, _, _ = endpoint
        context.diagnostics.update({"structured_endpoint": api, "filters_preserved": True, "pages": []})
        jobs: list[JobSummary] = []
        seen: set[str] = set()
        offset, limit = 0, min(20, context.max_jobs)
        query = urlsplit(context.url).query
        for page in range(50):
            if context.cancel_event.is_set(): break
            payload = {"appliedFacets": {}, "limit": limit, "offset": offset, "searchText": ""}
            response = self.client.request("POST", api, json=payload, headers={"Content-Type": "application/json", "Referer": context.url})
            data = response.json()
            context.diagnostics["source_reported_count"] = data.get("total")
            items = data.get("jobPostings") or data.get("jobs") or []
            context.diagnostics["pages"].append({"page": page + 1, "status": response.status_code, "jobs": len(items), "query": query})
            added = 0
            for item in items:
                external = item.get("externalPath") or item.get("url")
                if not external: continue
                url = urljoin(context.url, external)
                if url in seen: continue
                seen.add(url); added += 1
                jobs.append(JobSummary(id=str(item.get("bulletFields", [""])[0] or item.get("jobReqId") or external.rsplit("_", 1)[-1]), title=item.get("title", "Untitled job"), url=url, location=item.get("locationsText") or item.get("location"), posted_date=item.get("postedOn") or item.get("postedDate"), source_adapter=self.name, company=item.get("company")))
                if len(jobs) >= context.max_jobs: return jobs
            if not items or not added or len(items) < limit: break
            offset += len(items)
        if not jobs: raise JobDiscoveryError("Workday responded, but no jobs were found for the supplied filters.")
        return jobs

    def fetch_job_details(self, job: JobSummary, context: ScrapeContext) -> JobDetails:
        endpoint = self.endpoint_from_url(context.url, context.html)
        data = None
        if endpoint:
            api, tenant, site = endpoint
            path = urlsplit(job.url).path
            external = path[path.lower().find("/job/"):] if "/job/" in path.lower() else path
            detail_url = api.rsplit("/jobs", 1)[0] + "/job/" + quote(external.split("/job/", 1)[-1], safe="/")
            try: data = self.client.request("GET", detail_url).json().get("jobPostingInfo")
            except Exception: data = None
        if data:
            description = clean_html(data.get("jobDescription", ""))
            sections = extract_sections(description)
            return JobDetails(**job.model_dump(), title=data.get("title") or job.title, location=data.get("location") or job.location, posted_date=data.get("startDate") or job.posted_date, description_text=description, responsibilities_text=sections.get("responsibilities"), qualifications_text=sections.get("qualifications"), preferred_qualifications_text=sections.get("preferred"), employment_type=data.get("timeType"), company=data.get("company") or job.company)
        response = self.client.request("GET", job.url)
        description = clean_html(response.text); sections = extract_sections(description)
        return JobDetails(**job.model_dump(), description_text=description, responsibilities_text=sections.get("responsibilities"), qualifications_text=sections.get("qualifications"), preferred_qualifications_text=sections.get("preferred"))
