import re
from urllib.parse import urlsplit


def detect_workday(url: str, html: str = "") -> bool:
    host = (urlsplit(url).hostname or "").lower()
    path = urlsplit(url).path.lower()
    signals = 0
    signals += bool(re.search(r"(?:^|\.)wd\d+(?:\.|$)", host))
    signals += "myworkdayjobs.com" in host or "myworkdaysite.com" in host
    signals += "/wday/cxs/" in html.lower() or "workday" in html.lower()
    signals += "/job/" in path and any(x in path for x in ("external", "career", "job"))
    signals += "workday" in host
    return signals >= 2 or "myworkdayjobs.com" in host


def detect_greenhouse(url: str, html: str = "") -> bool:
    value = f"{url} {html[:200_000]}".lower()
    return "greenhouse.io" in value or "boards-api.greenhouse.io" in value


def detect_lever(url: str, html: str = "") -> bool:
    value = f"{url} {html[:200_000]}".lower()
    return "jobs.lever.co" in value or "api.lever.co/v0/postings" in value


def detection_signals(url: str, html: str) -> list[str]:
    signals = []
    if detect_workday(url, html): signals.append("Workday hostname/page signals")
    if detect_greenhouse(url, html): signals.append("Greenhouse board/API signals")
    if detect_lever(url, html): signals.append("Lever posting/API signals")
    if "application/ld+json" in html.lower(): signals.append("Schema.org JSON-LD")
    return signals

