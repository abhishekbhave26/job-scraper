import json

import pytest

from career_matcher.adapters.detector import detect_workday
from career_matcher.adapters.generic import GenericHTMLAdapter
from career_matcher.adapters.greenhouse import GreenhouseAdapter
from career_matcher.adapters.workday import WorkdayAdapter
from career_matcher.matching.keyword_matcher import contains
from career_matcher.matching.scorer import score_job
from career_matcher.models import JobDetails, MatchMode, ScrapeContext, SearchCriteria
from career_matcher.scraping.text_cleaner import clean_html
from career_matcher.scraping.url_utils import normalize_url, validate_public_url


def test_workday_branded_and_standard_detection():
    assert detect_workday("https://nvidia.wd5.nvidiajobs.com/External/job/x")
    assert detect_workday("https://acme.wd1.myworkdayjobs.com/en-US/Jobs")
    assert not detect_workday("https://example.com/jobs")


def test_workday_locale_path_uses_career_site_not_locale():
    result = WorkdayAdapter.endpoint_from_url(
        "https://nvidia.wd5.nvidiajobs.com/en-US/NVIDIAExternalCareerSite"
    )
    assert result is not None
    assert result[0].endswith("/wday/cxs/nvidia/NVIDIAExternalCareerSite/jobs")


def test_greenhouse_token_from_dynamic_page_markup():
    context = ScrapeContext(
        url="https://www.coreweave.com/careers",
        html="<div data-board-id='coreweave'></div>",
    )
    assert GreenhouseAdapter()._token(context) == "coreweave"


def test_url_safety_and_normalization():
    assert normalize_url("HTTPS://EXAMPLE.COM/jobs/?b=2&a=1#x") == "https://example.com/jobs?a=1&b=2"
    with pytest.raises(ValueError): validate_public_url("file:///etc/passwd", resolve=False)
    with pytest.raises(ValueError): validate_public_url("http://localhost/jobs", resolve=False)


def test_keyword_boundaries_and_case():
    assert contains("Lean manufacturing", "lean")
    assert not contains("A clean room", "lean")
    assert contains("Six Sigma leader", "six sigma")
    assert not contains("six sigma", "Six Sigma", case_sensitive=True)


def test_clean_html():
    assert clean_html("<nav>Menu</nav><main><h1>Role</h1><p>Build things.</p></main><script>x()</script>") == "Role\nBuild things."


def test_scoring_any_all_and_exclusion():
    job = JobDetails(id="1", title="Lean Program Manager", url="https://example.com/job/1", location="Remote, US", source_adapter="test", description_text="Six Sigma process improvement", qualifications_text="Lean certification", responsibilities_text="Lead DMAIC projects")
    criteria = SearchCriteria(careers_url="https://example.com/jobs", required_keywords=["Lean", "Six Sigma"], preferred_keywords=["DMAIC"], target_titles=["Program Manager"], locations=["Remote"])
    result = score_job(job, criteria)
    assert result.qualified and 0 <= result.final_score <= 100
    criteria.required_keywords.append("Kaizen"); criteria.match_mode = MatchMode.ALL
    assert not score_job(job, criteria).qualified
    criteria.match_mode = MatchMode.ANY; criteria.excluded_keywords = ["Program Manager"]
    assert not score_job(job, criteria).qualified


def test_blank_criteria_does_not_award_default_points():
    job = JobDetails(
        id="1",
        title="Engineer",
        url="https://example.com/job/1",
        source_adapter="test",
        description_text="Build systems.",
    )
    result = score_job(job, SearchCriteria(careers_url="https://example.com/jobs"))
    assert result.final_score == 0


def test_generic_jsonld_discovery():
    html = '<script type="application/ld+json">' + json.dumps({"@type": "JobPosting", "title": "Engineer", "url": "/job/1", "jobLocation": {"address": {"addressLocality": "Austin"}}}) + "</script>"
    jobs = GenericHTMLAdapter().discover_jobs(ScrapeContext(url="https://example.com/careers", html=html))
    assert jobs[0].title == "Engineer" and jobs[0].location == "Austin"


def test_generic_ignores_careers_navigation_links():
    html = """
    <a href='/careers/notice-on-recruitment-fraud'>Notice on recruitment fraud</a>
    <a href='/careers/eu'>Openings in Europe</a>
    <a href='/jobs/123-engineer'>Software Engineer</a>
    """
    jobs = GenericHTMLAdapter().discover_jobs(
        ScrapeContext(url="https://example.com/careers", html=html)
    )
    assert [job.title for job in jobs] == ["Software Engineer"]
