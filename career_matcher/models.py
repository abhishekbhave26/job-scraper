from __future__ import annotations

from enum import StrEnum
from threading import Event
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class MatchMode(StrEnum):
    ANY = "Match any required keyword"
    ALL = "Match all required keywords"
    RANK_ALL = "Rank all jobs without requiring exact keyword matches"


class ExclusionMode(StrEnum):
    EXCLUDE = "Exclude job entirely"
    PENALIZE = "Apply score penalty"


class JobSummary(BaseModel):
    id: str
    title: str
    url: str
    location: str | None = None
    department: str | None = None
    posted_date: str | None = None
    source_adapter: str
    company: str | None = None


class JobDetails(JobSummary):
    description_text: str = ""
    responsibilities_text: str | None = None
    qualifications_text: str | None = None
    preferred_qualifications_text: str | None = None
    employment_type: str | None = None
    raw_text: str | None = None


class MatchExcerpt(BaseModel):
    keyword: str
    section: str
    excerpt: str


class MatchResult(BaseModel):
    final_score: float
    keyword_score: float
    semantic_score: float | None = None
    title_score: float
    location_score: float
    matched_required_keywords: list[str] = Field(default_factory=list)
    matched_preferred_keywords: list[str] = Field(default_factory=list)
    matched_excluded_keywords: list[str] = Field(default_factory=list)
    excerpts: list[MatchExcerpt] = Field(default_factory=list)
    explanation: list[str] = Field(default_factory=list)
    qualified: bool = True


class SearchCriteria(BaseModel):
    careers_url: HttpUrl
    required_keywords: list[str] = Field(default_factory=list)
    preferred_keywords: list[str] = Field(default_factory=list)
    excluded_keywords: list[str] = Field(default_factory=list)
    target_titles: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    target_profile_text: str = ""
    max_jobs: int = Field(200, ge=1, le=1000)
    result_count: int = Field(10, ge=1, le=100)
    match_mode: MatchMode = MatchMode.ANY
    exclusion_mode: ExclusionMode = ExclusionMode.EXCLUDE
    exclusion_penalty: float = Field(40, ge=0, le=100)
    exact_phrase: bool = True
    case_sensitive: bool = False
    semantic_enabled: bool = False


class ScrapeContext(BaseModel):
    url: str
    html: str = ""
    max_jobs: int = 200
    cookies: dict[str, str] = Field(default_factory=dict)
    diagnostics: dict[str, Any] = Field(default_factory=dict)
    cancel_event: Any = Field(default_factory=Event, exclude=True)

    model_config = {"arbitrary_types_allowed": True}


class RankedJob(BaseModel):
    job: JobDetails
    match: MatchResult
    error: str | None = None

