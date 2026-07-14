from __future__ import annotations

import logging
import time

from career_matcher.adapters import select_adapter
from career_matcher.adapters.registry import playwright_fallback
from career_matcher.config import settings
from career_matcher.exceptions import JobDiscoveryError
from career_matcher.matching.scorer import score_job
from career_matcher.models import JobDetails, RankedJob, ScrapeContext, SearchCriteria
from career_matcher.storage.repositories import Repository

log = logging.getLogger("career_matcher.scan")


class ScanService:
    def __init__(self, repo: Repository): self.repo = repo
    def run(self, criteria: SearchCriteria, progress=None, cancel_event=None, force_refresh=False):
        started = time.monotonic(); context = ScrapeContext(url=str(criteria.careers_url), max_jobs=criteria.max_jobs)
        if cancel_event: context.cancel_event = cancel_event
        if progress: progress("Loading careers page", 0, {})
        try:
            from career_matcher.scraping.http_client import HttpClient
            with HttpClient() as client:
                landing = client.request("GET", context.url); context.html = landing.text; context.diagnostics.update({"final_url": str(landing.url), "status_codes": [landing.status_code]})
        except Exception as exc:
            context.diagnostics.setdefault("warnings", []).append(f"Initial HTTP load failed: {type(exc).__name__}")
        adapter = select_adapter(context)
        try: jobs = adapter.discover_jobs(context)
        except JobDiscoveryError:
            adapter = playwright_fallback(); jobs = adapter.discover_jobs(context)
        stats = {"discovered": len(jobs), "analyzed": 0, "qualified": 0, "failed": 0, "cache_hits": 0}
        results = []
        for index, summary in enumerate(jobs):
            if context.cancel_event.is_set(): break
            if progress: progress(f"Analyzing job {index + 1} of {len(jobs)}", (index + 1) / max(1, len(jobs)), stats)
            try:
                details = None if force_refresh else self.repo.cached_job(summary.url, settings.cache_hours)
                if details: stats["cache_hits"] += 1
                else: details = adapter.fetch_job_details(summary, context); self.repo.cache_job(details)
                match = score_job(details, criteria); results.append(RankedJob(job=details, match=match)); stats["analyzed"] += 1
                stats["qualified"] += int(match.qualified)
            except Exception as exc:
                log.exception("Job failed: %s", summary.url); stats["failed"] += 1
                results.append(RankedJob(job=JobDetails(**summary.model_dump(), description_text=""), match=score_job(JobDetails(**summary.model_dump(), description_text=""), criteria), error=str(exc)))
        if criteria.semantic_enabled and criteria.target_profile_text.strip():
            if progress:
                progress("Calculating local semantic similarity", 1.0, stats)
            from career_matcher.matching.semantic_matcher import SemanticMatcher

            successful = [item for item in results if not item.error]
            semantic_scores = SemanticMatcher(str(settings.db_path)).score(
                criteria.target_profile_text,
                [item.job.description_text for item in successful],
            )
            for item, semantic_score in zip(successful, semantic_scores, strict=True):
                item.match = score_job(item.job, criteria, semantic_score)
        results.sort(key=lambda x: x.match.final_score, reverse=True)
        duration = time.monotonic() - started; status = "cancelled" if context.cancel_event.is_set() else "completed"
        self.repo.save_scan(search_name=None, url=context.url, adapter=adapter.name, stats=stats, duration=duration, status=status, diagnostics=context.diagnostics, results=results)
        return results, stats, context.diagnostics, adapter.name, duration, status
