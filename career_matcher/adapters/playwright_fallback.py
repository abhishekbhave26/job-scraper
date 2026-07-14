from __future__ import annotations

import hashlib
import re
from urllib.parse import urljoin

from career_matcher.config import settings
from career_matcher.exceptions import JobDiscoveryError, PermissionOrBlockedError
from career_matcher.models import JobDetails, JobSummary
from career_matcher.scraping.text_cleaner import clean_html

from .base import CareerSiteAdapter


class PlaywrightFallbackAdapter(CareerSiteAdapter):
    name = "Playwright fallback"
    def supports(self, context): return True
    def discover_jobs(self, context):
        try: from playwright.sync_api import sync_playwright
        except ImportError as exc: raise JobDiscoveryError("Playwright is not installed.") from exc
        jobs = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=settings.headless); page = browser.new_page()
            responses = []
            page.on("response", lambda r: responses.append(r.url) if "job" in r.url.lower() else None)
            response = page.goto(context.url, wait_until="domcontentloaded", timeout=45_000)
            if response and response.status in {401, 403, 429}: raise PermissionOrBlockedError("The website blocked automated access. The application will not attempt to bypass it.")
            page.wait_for_timeout(1200)
            for _ in range(8):
                if context.cancel_event.is_set(): break
                button = page.get_by_text(re.compile(r"load more|show more|next", re.I)).first
                if button.count() and button.is_visible():
                    try: button.click(timeout=1500); page.wait_for_timeout(600)
                    except Exception: pass
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)"); page.wait_for_timeout(400)
            for anchor in page.locator("a[href]").all():
                href = anchor.get_attribute("href") or ""; title = (anchor.inner_text() or "").strip()
                if title and re.search(r"/(jobs?|positions?|requisitions?)/", href, re.I):
                    url = urljoin(context.url, href); jobs.append(JobSummary(id=hashlib.sha1(url.encode()).hexdigest()[:16], title=title, url=url, source_adapter=self.name))
            context.html = page.content(); context.diagnostics.update({"browser_fallback": True, "captured_job_responses": responses[:20]}); browser.close()
        unique = list({x.url: x for x in jobs}.values())[:context.max_jobs]
        if not unique: raise JobDiscoveryError("Browser rendering completed, but no job postings were discovered.")
        return unique
    def fetch_job_details(self, job, context):
        html = self.client.request("GET", job.url).text
        return JobDetails(**job.model_dump(), description_text=clean_html(html))

