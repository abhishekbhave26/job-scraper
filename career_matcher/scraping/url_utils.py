from __future__ import annotations

import ipaddress
import socket
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from career_matcher.config import settings


def validate_public_url(url: str, resolve: bool = True) -> str:
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("Enter a complete HTTP or HTTPS careers URL.")
    if parts.username or parts.password:
        raise ValueError("URLs containing credentials are not supported.")
    host = parts.hostname.lower().rstrip(".")
    if host == "localhost" or host.endswith(".localhost"):
        raise ValueError("Local and private-network URLs are not allowed.")
    try:
        addresses = [ipaddress.ip_address(host)]
    except ValueError:
        addresses = []
        if resolve:
            try:
                addresses = [ipaddress.ip_address(x[4][0]) for x in socket.getaddrinfo(host, 443)]
            except socket.gaierror as exc:
                raise ValueError("The URL hostname could not be resolved.") from exc
    if not settings.allow_private_urls and any(not ip.is_global for ip in addresses):
        raise ValueError("Local and private-network URLs are not allowed.")
    return urlunsplit(parts)


def normalize_url(url: str, base: str | None = None) -> str:
    parts = urlsplit(urljoin(base or url, url))
    query = urlencode(sorted(parse_qsl(parts.query, keep_blank_values=True)))
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, query, ""))

