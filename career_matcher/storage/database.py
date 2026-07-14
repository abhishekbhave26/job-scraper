from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS saved_searches (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, criteria_json TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY, search_name TEXT, careers_url TEXT NOT NULL, adapter TEXT, discovered INTEGER DEFAULT 0, analyzed INTEGER DEFAULT 0, qualified INTEGER DEFAULT 0, failed INTEGER DEFAULT 0, duration REAL DEFAULT 0, status TEXT, diagnostics_json TEXT, results_json TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS job_cache (url TEXT PRIMARY KEY, content_hash TEXT, details_json TEXT NOT NULL, fetched_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS favorites (url TEXT PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS embedding_cache (content_hash TEXT PRIMARY KEY, vector BLOB, model TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""


class Database:
    def __init__(self, path):
        self.path = Path(path); self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db: db.executescript(SCHEMA)
    def connect(self):
        db = sqlite3.connect(self.path); db.row_factory = sqlite3.Row; return db

