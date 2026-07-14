import html
import re

from bs4 import BeautifulSoup


def clean_html(value: str) -> str:
    soup = BeautifulSoup(value or "", "lxml")
    for tag in soup(["script", "style", "nav", "header", "footer", "noscript", "svg"]):
        tag.decompose()
    for node in soup.select('[class*="cookie" i], [id*="cookie" i], [class*="banner" i]'):
        node.decompose()
    text = soup.get_text("\n", strip=True)
    text = html.unescape(text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


SECTION_NAMES = {
    "responsibilities": ("responsibilities", "what you will do", "what you'll do"),
    "qualifications": ("minimum qualifications", "required qualifications", "what we need to see"),
    "preferred": ("preferred qualifications", "ways to stand out", "nice to have"),
}


def extract_sections(text: str) -> dict[str, str]:
    found: list[tuple[int, str, int]] = []
    lowered = text.lower()
    for section, headings in SECTION_NAMES.items():
        for heading in headings:
            match = re.search(rf"(?m)^\s*{re.escape(heading)}\s*:?[\s]*$", lowered)
            if match:
                found.append((match.start(), section, match.end()))
                break
    found.sort()
    result: dict[str, str] = {}
    for index, (_, section, start) in enumerate(found):
        end = found[index + 1][0] if index + 1 < len(found) else len(text)
        result[section] = text[start:end].strip()
    return result

