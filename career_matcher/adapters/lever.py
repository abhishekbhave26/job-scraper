from urllib.parse import urlsplit

from career_matcher.models import JobDetails, JobSummary
from career_matcher.scraping.text_cleaner import clean_html

from .base import CareerSiteAdapter
from .detector import detect_lever


class LeverAdapter(CareerSiteAdapter):
    name = "Lever"
    def supports(self, context): return detect_lever(context.url, context.html)
    def _company(self, context): return next((x for x in urlsplit(context.url).path.split("/") if x), "")
    def discover_jobs(self, context):
        data = self.client.request("GET", f"https://api.lever.co/v0/postings/{self._company(context)}?mode=json").json()
        return [JobSummary(id=x["id"], title=x["text"], url=x["hostedUrl"], location=x.get("categories", {}).get("location"), department=x.get("categories", {}).get("team"), source_adapter=self.name) for x in data[:context.max_jobs]]
    def fetch_job_details(self, job, context):
        data = self.client.request("GET", f"https://api.lever.co/v0/postings/{self._company(context)}/{job.id}").json()
        return JobDetails(**job.model_dump(), description_text=clean_html(data.get("descriptionPlain") or data.get("description", "")), employment_type=data.get("categories", {}).get("commitment"))

