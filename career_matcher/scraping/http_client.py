from __future__ import annotations

import time

import httpx

from career_matcher.config import settings

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 CareerJobMatcher/1.0"


class HttpClient:
    def __init__(self) -> None:
        self.client = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json"},
            timeout=settings.request_timeout,
            follow_redirects=True,
            limits=httpx.Limits(max_connections=settings.max_concurrency),
        )

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        last: Exception | None = None
        for attempt in range(3):
            try:
                response = self.client.request(method, url, **kwargs)
                response.raise_for_status()
                return response
            except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError) as exc:
                last = exc
                if attempt < 2 and (not isinstance(exc, httpx.HTTPStatusError) or exc.response.status_code >= 500):
                    time.sleep(0.4 * (attempt + 1))
                    continue
                raise
        raise RuntimeError("Request failed") from last

    def close(self) -> None:
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

