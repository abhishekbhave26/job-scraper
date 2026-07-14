from __future__ import annotations

from career_matcher.models import ExclusionMode, JobDetails, MatchMode, MatchResult, SearchCriteria

from .excerpts import excerpts_for
from .keyword_matcher import matched


def score_job(job: JobDetails, criteria: SearchCriteria, semantic_score: float | None = None) -> MatchResult:
    sections = {"Title": job.title, "Qualifications": job.qualifications_text or "", "Responsibilities": job.responsibilities_text or "", "Preferred Qualifications": job.preferred_qualifications_text or "", "Description": job.description_text}
    full = "\n".join(sections.values())
    options = (criteria.exact_phrase, criteria.case_sensitive)
    required = matched(full, criteria.required_keywords, *options)
    preferred = matched(full, criteria.preferred_keywords, *options)
    excluded = matched(full + "\n" + job.title, criteria.excluded_keywords, *options)
    title_matches = matched(job.title, criteria.target_titles, *options)
    location_matches = matched(job.location or "", criteria.locations, *options)
    if not criteria.required_keywords: required_ratio = 1.0
    else: required_ratio = len(required) / len(criteria.required_keywords)
    preferred_ratio = len(preferred) / len(criteria.preferred_keywords) if criteria.preferred_keywords else 0
    required_points = 40 * required_ratio
    preferred_points = 15 * preferred_ratio
    title_points = 15 * (1 if not criteria.target_titles else bool(title_matches))
    location_points = 5 * (1 if not criteria.locations else bool(location_matches))
    qualification_hits = len(matched(job.qualifications_text or "", criteria.required_keywords, *options))
    responsibility_hits = len(matched(job.responsibilities_text or "", criteria.required_keywords, *options))
    qualification_points = 10 * min(1, qualification_hits / max(1, len(criteria.required_keywords)))
    responsibility_points = 10 * min(1, responsibility_hits / max(1, len(criteria.required_keywords)))
    deterministic = min(100, required_points + preferred_points + title_points + location_points + qualification_points + responsibility_points)
    qualified = criteria.match_mode == MatchMode.RANK_ALL or not criteria.required_keywords or (bool(required) if criteria.match_mode == MatchMode.ANY else len(required) == len(criteria.required_keywords))
    explanation = []
    for word in required + preferred:
        section = next((name for name, text in sections.items() if word in matched(text, [word], *options)), "Description")
        explanation.append(f'Matched “{word}” in {section.lower()}.')
    if title_matches: explanation.append(f'Title matched “{title_matches[0]}.”')
    if location_matches: explanation.append(f'Location matched “{location_matches[0]}.”')
    if excluded:
        explanation.append("Excluded keyword matched: " + ", ".join(excluded) + ".")
        if criteria.exclusion_mode == ExclusionMode.EXCLUDE: qualified = False
        else: deterministic = max(0, deterministic - criteria.exclusion_penalty)
    final = deterministic if semantic_score is None else deterministic * 0.8 + semantic_score * 0.2
    return MatchResult(final_score=round(final, 2), keyword_score=round(deterministic, 2), semantic_score=None if semantic_score is None else round(semantic_score, 2), title_score=title_points, location_score=location_points, matched_required_keywords=required, matched_preferred_keywords=preferred, matched_excluded_keywords=excluded, excerpts=excerpts_for(sections, required + preferred, *options), explanation=explanation or ["No configured keyword or preference matches."], qualified=qualified)

