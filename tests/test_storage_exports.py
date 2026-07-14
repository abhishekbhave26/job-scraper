from career_matcher.matching.scorer import score_job
from career_matcher.models import JobDetails, RankedJob, SearchCriteria
from career_matcher.services.export_service import to_csv, to_json
from career_matcher.storage.database import Database
from career_matcher.storage.repositories import Repository


def test_cache_and_exports(tmp_path):
    repo = Repository(Database(tmp_path / "test.db"))
    job = JobDetails(id="1", title="Engineer", url="https://example.com/job/1", source_adapter="test", description_text="Python")
    repo.cache_job(job)
    assert repo.cached_job(job.url, 24).title == "Engineer"
    ranked = [RankedJob(job=job, match=score_job(job, SearchCriteria(careers_url="https://example.com/jobs", required_keywords=["Python"])))]
    assert b"Job Title" in to_csv(ranked)
    assert b'"Engineer"' in to_json(ranked)

