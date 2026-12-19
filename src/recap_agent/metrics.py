import re
import unicodedata

from pydantic import BaseModel


class CoverageResult(BaseModel):
    score: float
    found: list[str]
    missing: list[str]


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text.lower()).strip()


def ticket_coverage(expected_tickets: list[str], text: str) -> CoverageResult:
    haystack = _normalize(text)
    found = [ticket for ticket in expected_tickets if _normalize(ticket) in haystack]
    missing = [ticket for ticket in expected_tickets if ticket not in found]
    score = len(found) / len(expected_tickets) if expected_tickets else 1.0
    return CoverageResult(score=score, found=found, missing=missing)
