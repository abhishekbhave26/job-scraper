import re

from career_matcher.models import MatchExcerpt

from .keyword_matcher import contains


def excerpts_for(sections: dict[str, str], keywords: list[str], exact=True, case_sensitive=False, limit=5):
    result = []
    seen = set()
    for keyword in keywords:
        for section, text in sections.items():
            if not contains(text, keyword, exact, case_sensitive): continue
            sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
            snippet = next((x.strip() for x in sentences if contains(x, keyword, exact, case_sensitive)), "")
            snippet = snippet[:420]
            key = snippet.casefold()
            if snippet and key not in seen:
                result.append(MatchExcerpt(keyword=keyword, section=section, excerpt=snippet)); seen.add(key)
                break
        if len(result) >= limit: break
    return result

