from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _boolean(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    db_path: Path = Path(os.getenv("CAREER_MATCHER_DB_PATH", "data/career_matcher.db"))
    log_level: str = os.getenv("CAREER_MATCHER_LOG_LEVEL", "INFO")
    headless: bool = _boolean("CAREER_MATCHER_HEADLESS", True)
    request_timeout: float = float(os.getenv("CAREER_MATCHER_REQUEST_TIMEOUT", "30"))
    max_concurrency: int = min(5, max(1, int(os.getenv("CAREER_MATCHER_MAX_CONCURRENCY", "3"))))
    cache_hours: int = int(os.getenv("CAREER_MATCHER_CACHE_HOURS", "24"))
    allow_private_urls: bool = _boolean("CAREER_MATCHER_ALLOW_PRIVATE_URLS", False)


settings = Settings()

