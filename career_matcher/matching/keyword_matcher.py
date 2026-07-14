from __future__ import annotations

import re
import unicodedata


def normalize(text: str, case_sensitive: bool = False) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = re.sub(r"[^\w\s+.#/-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if case_sensitive else text.casefold()


def contains(text: str, keyword: str, exact_phrase: bool = True, case_sensitive: bool = False) -> bool:
    haystack, needle = normalize(text, case_sensitive), normalize(keyword, case_sensitive)
    if not needle: return False
    if not exact_phrase: return all(part in haystack for part in needle.split())
    if re.fullmatch(r"[\w]+", needle): return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", haystack) is not None
    return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", haystack) is not None


def matched(text: str, keywords: list[str], exact_phrase=True, case_sensitive=False) -> list[str]:
    return [k for k in keywords if contains(text, k, exact_phrase, case_sensitive)]

