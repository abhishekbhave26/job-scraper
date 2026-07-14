from abc import ABC, abstractmethod

from career_matcher.models import JobDetails, JobSummary, ScrapeContext
from career_matcher.scraping.http_client import HttpClient


class CareerSiteAdapter(ABC):
    name: str

    def __init__(self, client: HttpClient | None = None) -> None:
        self.client = client or HttpClient()

    @abstractmethod
    def supports(self, context: ScrapeContext) -> bool: ...

    @abstractmethod
    def discover_jobs(self, context: ScrapeContext) -> list[JobSummary]: ...

    @abstractmethod
    def fetch_job_details(self, job: JobSummary, context: ScrapeContext) -> JobDetails: ...

