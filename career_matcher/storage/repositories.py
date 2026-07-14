import json

from career_matcher.models import JobDetails

from .database import Database


class Repository:
    def __init__(self, db: Database): self.db = db
    def save_search(self, name, criteria):
        with self.db.connect() as c: c.execute("INSERT INTO saved_searches(name,criteria_json) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET criteria_json=excluded.criteria_json,updated_at=CURRENT_TIMESTAMP", (name, criteria.model_dump_json()))
    def searches(self):
        with self.db.connect() as c: return [dict(x) for x in c.execute("SELECT * FROM saved_searches ORDER BY updated_at DESC")]
    def delete_search(self, row_id):
        with self.db.connect() as c: c.execute("DELETE FROM saved_searches WHERE id=?", (row_id,))
    def cached_job(self, url, hours):
        with self.db.connect() as c:
            row = c.execute("SELECT details_json FROM job_cache WHERE url=? AND fetched_at >= datetime('now', ?)", (url, f"-{hours} hours")).fetchone()
        return JobDetails.model_validate_json(row[0]) if row else None
    def cache_job(self, job):
        with self.db.connect() as c: c.execute("INSERT INTO job_cache(url,content_hash,details_json) VALUES(?,?,?) ON CONFLICT(url) DO UPDATE SET content_hash=excluded.content_hash,details_json=excluded.details_json,fetched_at=CURRENT_TIMESTAMP", (job.url, str(hash(job.description_text)), job.model_dump_json()))
    def save_scan(self, *, search_name, url, adapter, stats, duration, status, diagnostics, results):
        with self.db.connect() as c:
            cur = c.execute("INSERT INTO scans(search_name,careers_url,adapter,discovered,analyzed,qualified,failed,duration,status,diagnostics_json,results_json) VALUES(?,?,?,?,?,?,?,?,?,?,?)", (search_name, url, adapter, stats["discovered"], stats["analyzed"], stats["qualified"], stats["failed"], duration, status, json.dumps(diagnostics, default=str), json.dumps([x.model_dump(mode="json") for x in results])))
            return cur.lastrowid
    def scans(self):
        with self.db.connect() as c: return [dict(x) for x in c.execute("SELECT * FROM scans ORDER BY created_at DESC LIMIT 100")]

