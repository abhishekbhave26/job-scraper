from __future__ import annotations

import threading

import pandas as pd
import streamlit as st

from career_matcher.config import settings
from career_matcher.exceptions import CareerMatcherError
from career_matcher.logging_config import configure_logging
from career_matcher.models import ExclusionMode, MatchMode, SearchCriteria
from career_matcher.scraping.url_utils import validate_public_url
from career_matcher.services.export_service import to_csv, to_json
from career_matcher.services.scan_service import ScanService
from career_matcher.storage.database import Database
from career_matcher.storage.repositories import Repository

configure_logging()
st.set_page_config(page_title="Career Job Matcher", page_icon="🎯", layout="wide")
repo = Repository(Database(settings.db_path))


def words(value: str) -> list[str]:
    return list(dict.fromkeys(x.strip() for line in value.splitlines() for x in line.split(",") if x.strip()))


def current_results(): return st.session_state.get("results", [])


st.title("Career Job Matcher")
st.caption("Paste a filtered careers-page URL, enter your target keywords, and rank the most relevant jobs.")
tabs = st.tabs(["New Scan", "Results", "Saved Searches", "Scan History", "Settings", "Diagnostics"])

with tabs[0]:
    with st.form("scan"):
        url = st.text_input("Careers URL", placeholder="https://nvidia.wd5.nvidiajobs.com/...")
        left, middle, right = st.columns(3)
        required = left.text_area("Required keywords", placeholder="Six Sigma\nLean\nDMAIC")
        preferred = middle.text_area("Preferred keywords", placeholder="operational excellence\nprocess optimization")
        excluded = right.text_area("Excluded keywords", placeholder="Intern\nVice President\nDirector")
        target_titles = left.text_area("Target titles", placeholder="Program Manager\nProcess Engineer")
        locations = middle.text_area("Location preferences", placeholder="United States\nRemote\nSanta Clara")
        exclusion_mode = right.radio("Excluded keyword behavior", list(ExclusionMode), format_func=str)
        profile = st.text_area("Target profile text (optional)", height=130, help="Professional summary, resume text, or an ideal role description. Never sent to an external AI API.")
        c1, c2, c3 = st.columns(3)
        max_jobs = c1.number_input("Maximum jobs to analyze", 1, 1000, 200)
        result_count = c2.number_input("Number of results to return", 1, 100, 10)
        match_mode = c3.selectbox("Match mode", list(MatchMode), format_func=str)
        b1, b2, b3, b4 = st.columns(4)
        exact = b1.checkbox("Exact phrase matching", True)
        case = b2.checkbox("Case sensitive", False)
        semantic = b3.checkbox("Enable local semantic similarity", False, help="May download a local model the first time; requires the optional semantic dependency.")
        force = b4.checkbox("Force refresh cached jobs", False)
        submitted = st.form_submit_button("Analyze Jobs", type="primary", use_container_width=True)
    if "cancel_event" not in st.session_state: st.session_state.cancel_event = threading.Event()
    if st.button("Cancel Scan", disabled=not st.session_state.get("scanning", False)):
        st.session_state.cancel_event.set(); st.warning("Cancellation requested. Completed partial results will be kept.")
    if submitted:
        try:
            validated = validate_public_url(url)
            criteria = SearchCriteria(careers_url=validated, required_keywords=words(required), preferred_keywords=words(preferred), excluded_keywords=words(excluded), target_titles=words(target_titles), locations=words(locations), target_profile_text=profile, max_jobs=max_jobs, result_count=result_count, match_mode=match_mode, exclusion_mode=exclusion_mode, exact_phrase=exact, case_sensitive=case, semantic_enabled=semantic and bool(profile.strip()))
            st.session_state.criteria = criteria; st.session_state.cancel_event = threading.Event(); st.session_state.scanning = True
            status_box = st.empty(); progress_bar = st.progress(0.0); metrics_box = st.empty()
            def update(message, fraction, stats):
                status_box.info(message); progress_bar.progress(min(1.0, fraction));
                if stats: metrics_box.caption(f"Analyzed: {stats['analyzed']} · Failed: {stats['failed']} · Cache hits: {stats['cache_hits']}")
            result = ScanService(repo).run(criteria, update, st.session_state.cancel_event, force)
            st.session_state.results, st.session_state.stats, st.session_state.diagnostics, st.session_state.adapter, st.session_state.duration, scan_status = result
            progress_bar.progress(1.0); status_box.success(f"Scan {scan_status}: {len(st.session_state.results)} results prepared. Open the Results tab.")
        except (ValueError, CareerMatcherError) as exc: st.error(str(exc))
        except Exception as exc: st.error("The scan could not be completed. Details were written to logs/career_matcher.log."); st.session_state.diagnostics = {"error": type(exc).__name__}
        finally: st.session_state.scanning = False

with tabs[1]:
    results = current_results(); stats = st.session_state.get("stats", {})
    if not results: st.info("Run or reopen a scan to view ranked results.")
    else:
        cols = st.columns(6)
        for col, (label, value) in zip(cols, [("Discovered", stats.get("discovered", 0)), ("Analyzed", stats.get("analyzed", 0)), ("Qualified", stats.get("qualified", 0)), ("Excluded", sum(not x.match.qualified for x in results)), ("Failed", stats.get("failed", 0)), ("Cache hits", stats.get("cache_hits", 0))]): col.metric(label, value)
        f1, f2, f3 = st.columns(3)
        minimum = f1.slider("Minimum score", 0, 100, 0)
        inclusion = f2.selectbox("Status", ["Qualified only", "All", "Excluded only"])
        sort = f3.selectbox("Sort", ["Highest final score", "Highest keyword score", "Highest semantic score", "Newest posting date", "Job title", "Location"])
        visible = [x for x in results if x.match.final_score >= minimum and (inclusion == "All" or x.match.qualified == (inclusion == "Qualified only"))]
        keys = {"Highest final score": lambda x: x.match.final_score, "Highest keyword score": lambda x: x.match.keyword_score, "Highest semantic score": lambda x: x.match.semantic_score or -1, "Newest posting date": lambda x: x.job.posted_date or "", "Job title": lambda x: x.job.title.casefold(), "Location": lambda x: (x.job.location or "").casefold()}
        visible.sort(key=keys[sort], reverse=sort.startswith("Highest") or sort.startswith("Newest")); limit = st.session_state.criteria.result_count if "criteria" in st.session_state else 10
        for rank, item in enumerate(visible[:limit], 1):
            j, m = item.job, item.match
            with st.expander(f"#{rank} · {j.title} — {m.final_score:.1f}", expanded=rank <= 3):
                st.markdown(f"**[{j.title}]({j.url})**  \n{j.company or 'Company not reported'} · {j.location or 'Location not reported'} · {j.department or 'Department not reported'}")
                a, b, c = st.columns(3); a.metric("Final score", m.final_score); b.metric("Keyword score", m.keyword_score); c.metric("Semantic score", m.semantic_score if m.semantic_score is not None else "Off")
                st.write(" ".join(m.explanation));
                for excerpt in m.excerpts: st.caption(f"{excerpt.keyword} · {excerpt.section}: “{excerpt.excerpt}”")
                if item.error: st.warning(f"Job detail failed: {item.error}")
        all_qualified = [x for x in results if x.match.qualified]
        d1, d2, d3, d4 = st.columns(4)
        d1.download_button("Top results CSV", to_csv(visible[:limit]), "career_matcher_top.csv", "text/csv")
        d2.download_button("Qualified CSV", to_csv(all_qualified), "career_matcher_qualified.csv", "text/csv")
        d3.download_button("All results CSV", to_csv(results), "career_matcher_all.csv", "text/csv")
        d4.download_button("Results JSON", to_json(results), "career_matcher_results.json", "application/json")

with tabs[2]:
    st.subheader("Saved searches")
    if "criteria" in st.session_state:
        name = st.text_input("Search name")
        if st.button("Save current search") and name.strip(): repo.save_search(name.strip(), st.session_state.criteria); st.success("Search saved."); st.rerun()
    searches = repo.searches()
    for row in searches:
        a, b, c = st.columns([3, 1, 1]); a.write(f"**{row['name']}** · {row['updated_at']}")
        if b.button("Load", key=f"load{row['id']}"): st.session_state.criteria = SearchCriteria.model_validate_json(row["criteria_json"]); st.success("Loaded. Its settings are available for reuse.")
        if c.button("Delete", key=f"delete{row['id']}"): repo.delete_search(row["id"]); st.rerun()

with tabs[3]:
    scans = repo.scans()
    if scans: st.dataframe(pd.DataFrame(scans).drop(columns=["results_json", "diagnostics_json"]), use_container_width=True, hide_index=True)
    else: st.info("No scan history yet.")

with tabs[4]:
    st.subheader("Runtime settings")
    st.code(f"Database: {settings.db_path}\nCache lifetime: {settings.cache_hours} hours\nHTTP timeout: {settings.request_timeout}s\nMax concurrency: {settings.max_concurrency}\nPlaywright headless: {settings.headless}")
    st.caption("Change these values with CAREER_MATCHER_* environment variables, then restart the app. Maximum concurrency is capped at 5.")

with tabs[5]:
    st.subheader("Diagnostics")
    st.json(st.session_state.get("diagnostics", {"message": "Diagnostics appear after a scan."}), expanded=True)
    st.caption("Detailed rotating logs: logs/career_matcher.log. Page bodies and cookies are never logged.")

