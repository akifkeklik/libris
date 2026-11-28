"""
Structural constraints in a free-text book query: page count and publication year.

Embeddings capture what a query is about, not numeric limits: "A Stephen King book under 300
pages" scored nDCG@5 0.022 on the live evaluation (docs/engineering/AI_LIVE_EVALUATION_REPORT.md,
multi_constraint). The limits are read here and applied as hard filters on catalog metadata.

Only explicit numbers are read ("under 300 pages", "2000'den sonra", "nach 2000"). Vague words
such as "short" or "recent" are left to semantic retrieval: turning them into a threshold would
invent a rule the reader did not state. Pure functions, no I/O.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Optional

MIN_YEAR = 1500
MAX_YEAR = 2099

_NUM = r"(\d{1,3}(?:[.,]\d{3})+|\d{1,5})"
_YEAR = r"(1[5-9]\d\d|20\d\d)"
_APOS = r"['’]?"
_PAGES_EN = r"(?:pages?|pp\.?)"
_PAGES_DE = r"seiten"


@dataclass(frozen=True)
class QueryConstraints:
    """Inclusive bounds; None means unbounded."""

    min_pages: Optional[int] = None
    max_pages: Optional[int] = None
    min_year: Optional[int] = None
    max_year: Optional[int] = None

    @property
    def is_empty(self) -> bool:
        return all(v is None for v in (self.min_pages, self.max_pages, self.min_year, self.max_year))

    @property
    def has_pages(self) -> bool:
        return self.min_pages is not None or self.max_pages is not None

    @property
    def has_years(self) -> bool:
        return self.min_year is not None or self.max_year is not None

    def matches(self, page_count: Optional[int], year: Optional[int]) -> bool:
        """A book with an unknown page count or year (0 or None) never satisfies that bound."""
        if self.has_pages:
            if not page_count or page_count <= 0:
                return False
            if self.min_pages is not None and page_count < self.min_pages:
                return False
            if self.max_pages is not None and page_count > self.max_pages:
                return False
        if self.has_years:
            if not year or year <= 0:
                return False
            if self.min_year is not None and year < self.min_year:
                return False
            if self.max_year is not None and year > self.max_year:
                return False
        return True

    def to_dict(self) -> Dict[str, int]:
        return {k: v for k, v in (("min_pages", self.min_pages), ("max_pages", self.max_pages),
                                  ("min_year", self.min_year), ("max_year", self.max_year)) if v is not None}


def _int(text: str) -> int:
    return int(re.sub(r"[.,]", "", text))


def _lower(query: str) -> str:
    # Turkish dotted/dotless capitals first, so "İ"/"I" do not become "i̇"/"i".
    return query.replace("İ", "i").replace("I", "ı").lower() if _looks_turkish(query) else query.lower()


def _looks_turkish(query: str) -> bool:
    return bool(re.search(r"[çğışöüÇĞİŞÖÜ]|sayfa", query, re.IGNORECASE))


# (pattern, bound, offset): the number in group 1 plus offset becomes the bound. Strict words
# ("under", "kısa", "unter") exclude the number itself, inclusive ones ("at most") keep it.
_PAGE_RULES = [
    # English
    (rf"\b(?:under|below|less than|fewer than|shorter than)\s+{_NUM}\s*{_PAGES_EN}", "max", -1),
    (rf"\b(?:at most|no more than|up to|max(?:imum)?(?: of)?)\s+{_NUM}\s*{_PAGES_EN}", "max", 0),
    (rf"\b{_NUM}\s*{_PAGES_EN}\s+or\s+(?:less|fewer|shorter)\b", "max", 0),
    (rf"\b(?:over|above|more than|longer than)\s+{_NUM}\s*{_PAGES_EN}", "min", 1),
    (rf"\b(?:at least|no fewer than|min(?:imum)?(?: of)?)\s+{_NUM}\s*{_PAGES_EN}", "min", 0),
    (rf"\b{_NUM}\s*\+\s*{_PAGES_EN}", "min", 0),
    (rf"\b{_NUM}\s*{_PAGES_EN}\s+or\s+(?:more|longer)\b", "min", 0),
    # Turkish
    (rf"\b{_NUM}\s*sayfa(?:dan|nın)\s+(?:daha\s+)?(?:kısa|az|altında)", "max", -1),
    (rf"\ben\s+fazla\s+{_NUM}\s*sayfa", "max", 0),
    (rf"\b{_NUM}\s*sayfa(?:yı)?\s+(?:geçmeyen|aşmayan)", "max", 0),
    (rf"\b{_NUM}\s*sayfaya\s+kadar", "max", 0),
    (rf"\b{_NUM}\s*sayfa\s+(?:ve|veya)\s+(?:altı|daha az)", "max", 0),
    (rf"\b{_NUM}\s*sayfa(?:dan|nın)\s+(?:daha\s+)?(?:uzun|fazla|çok|üzerinde|üstünde)", "min", 1),
    (rf"\ben\s+az\s+{_NUM}\s*sayfa", "min", 0),
    (rf"\b{_NUM}\s*sayfa\s+(?:ve|veya)\s+(?:üzeri|üstü|daha fazla)", "min", 0),
    # German
    (rf"\b(?:unter|weniger als|kürzer als)\s+{_NUM}\s*{_PAGES_DE}", "max", -1),
    (rf"\b(?:höchstens|maximal|bis zu)\s+{_NUM}\s*{_PAGES_DE}", "max", 0),
    (rf"\b(?:über|mehr als|länger als)\s+{_NUM}\s*{_PAGES_DE}", "min", 1),
    (rf"\bmindestens\s+{_NUM}\s*{_PAGES_DE}", "min", 0),
]

# Year ranges first: "between 1990 and 2000" must not also read as "after 1990".
_YEAR_RANGE_RULES = [
    rf"\bbetween\s+{_YEAR}\s+and\s+{_YEAR}\b",
    rf"\bfrom\s+{_YEAR}\s+to\s+{_YEAR}\b",
    rf"\b{_YEAR}\s+ile\s+{_YEAR}\s+arası",
    rf"\b{_YEAR}\s*[-–]\s*{_YEAR}\s+(?:arası|yılları arası)",
    rf"\bzwischen\s+{_YEAR}\s+und\s+{_YEAR}\b",
]

# Decades: "in the 1990s", "1990'lı yıllarda", "in den 1990er Jahren".
_DECADE_RULES = [
    r"\b(1[5-9]\d0|20\d0)['’]?s\b",
    r"\b(1[5-9]\d0|20\d0)['’]?(?:lı|li|lu|lü)\s+yıllar",
    r"\b(1[5-9]\d0|20\d0)er\b",
]

# (pattern, bound, offset) on a single year.
_YEAR_RULES = [
    # English: "after 2000" excludes 2000, "since 2000" keeps it.
    (rf"\b(?:published\s+|written\s+|released\s+)?after\s+{_YEAR}\b(?!\s*{_PAGES_EN})", "min", 1),
    (rf"\b(?:published\s+|written\s+|released\s+)?since\s+{_YEAR}\b", "min", 0),
    (rf"\b(?:published\s+|written\s+|released\s+)?before\s+{_YEAR}\b(?!\s*{_PAGES_EN})", "max", -1),
    (rf"\b(?:published|released)\s+in\s+{_YEAR}\b", "exact", 0),
    # Turkish
    (rf"\b{_YEAR}{_APOS}(?:den|dan|ten|tan)\s+sonra", "min", 1),
    (rf"\b{_YEAR}\s+sonrası", "min", 1),
    (rf"\b{_YEAR}{_APOS}(?:den|dan|ten|tan)\s+(?:beri|itibaren)", "min", 0),
    (rf"\b{_YEAR}{_APOS}(?:den|dan|ten|tan)\s+önce", "max", -1),
    (rf"\b{_YEAR}\s+öncesi", "max", -1),
    (rf"\b{_YEAR}\s+yılında\s+(?:yayımlanan|yayınlanan|çıkan)", "exact", 0),
    # German
    (rf"\bnach\s+{_YEAR}\b", "min", 1),
    (rf"\bseit\s+{_YEAR}\b", "min", 0),
    (rf"\bvor\s+{_YEAR}\b", "max", -1),
]

_COMPILED_PAGES = [(re.compile(p), b, o) for p, b, o in _PAGE_RULES]
_COMPILED_RANGES = [re.compile(p) for p in _YEAR_RANGE_RULES]
_COMPILED_DECADES = [re.compile(p) for p in _DECADE_RULES]
_COMPILED_YEARS = [(re.compile(p), b, o) for p, b, o in _YEAR_RULES]


def _tighten(current: Optional[int], new: int, bound: str) -> int:
    if current is None:
        return new
    return min(current, new) if bound == "max" else max(current, new)


def parse_query_constraints(query: str) -> QueryConstraints:
    """Explicit page and year limits in ``query`` (English, Turkish, German)."""
    if not query or not isinstance(query, str):
        return QueryConstraints()
    text = _lower(query)

    pages: Dict[str, Optional[int]] = {"min": None, "max": None}
    for pattern, bound, offset in _COMPILED_PAGES:
        for m in pattern.finditer(text):
            value = _int(m.group(1)) + offset
            if value > 0:
                pages[bound] = _tighten(pages[bound], value, bound)

    years: Dict[str, Optional[int]] = {"min": None, "max": None}
    consumed = text
    for pattern in _COMPILED_RANGES:
        for m in pattern.finditer(text):
            lo, hi = sorted((int(m.group(1)), int(m.group(2))))
            years["min"] = _tighten(years["min"], lo, "min")
            years["max"] = _tighten(years["max"], hi, "max")
            consumed = consumed.replace(m.group(0), " ")
    for pattern in _COMPILED_DECADES:
        for m in pattern.finditer(consumed):
            start = int(m.group(1))
            years["min"] = _tighten(years["min"], start, "min")
            years["max"] = _tighten(years["max"], start + 9, "max")
    for pattern, bound, offset in _COMPILED_YEARS:
        for m in pattern.finditer(consumed):
            value = int(m.group(1)) + offset
            if bound == "exact":
                years["min"] = _tighten(years["min"], value, "min")
                years["max"] = _tighten(years["max"], value, "max")
            else:
                years[bound] = _tighten(years[bound], value, bound)

    # Contradictory bounds ("under 100 and over 500 pages") filter nothing rather than everything.
    if pages["min"] is not None and pages["max"] is not None and pages["min"] > pages["max"]:
        pages = {"min": None, "max": None}
    if years["min"] is not None and years["max"] is not None and years["min"] > years["max"]:
        years = {"min": None, "max": None}
    for key in ("min", "max"):
        if years[key] is not None and not MIN_YEAR <= years[key] <= MAX_YEAR:
            years[key] = None

    return QueryConstraints(min_pages=pages["min"], max_pages=pages["max"],
                            min_year=years["min"], max_year=years["max"])
