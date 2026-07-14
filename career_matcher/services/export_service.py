import json

import pandas as pd


def result_rows(results):
    rows = []
    for rank, item in enumerate(results, 1):
        j, m = item.job, item.match
        rows.append({"Rank": rank, "Company": j.company, "Job Title": j.title, "Location": j.location, "Department": j.department, "Posted Date": j.posted_date, "Job ID": j.id, "Job URL": j.url, "Final Score": m.final_score, "Keyword Score": m.keyword_score, "Semantic Score": m.semantic_score, "Matched Required Keywords": "; ".join(m.matched_required_keywords), "Matched Preferred Keywords": "; ".join(m.matched_preferred_keywords), "Matched Excluded Keywords": "; ".join(m.matched_excluded_keywords), "Explanation": " ".join(m.explanation), "Source Adapter": j.source_adapter, "Qualified": m.qualified, "Error": item.error})
    return rows


def to_csv(results): return pd.DataFrame(result_rows(results)).to_csv(index=False).encode("utf-8")
def to_json(results): return json.dumps(result_rows(results), indent=2, ensure_ascii=False).encode("utf-8")

