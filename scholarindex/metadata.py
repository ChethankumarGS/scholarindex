"""Parse Crossref-style work records into flat articles and citation edges."""
import re
from dataclasses import dataclass, field


@dataclass
class Article:
    doi: str
    title: str
    authors: list
    journal: str
    year: int
    abstract: str = ""
    references: list = field(default_factory=list)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def parse_work(item: dict) -> Article:
    """Turn one Crossref 'work' dict into an Article. Raises ValueError when a required field is missing."""
    doi = (item.get("DOI") or "").strip().lower()
    titles = item.get("title") or []
    if not doi or not titles:
        raise ValueError("work needs a DOI and a title")
    authors = []
    for a in item.get("author") or []:
        name = " ".join(p for p in (a.get("given"), a.get("family")) if p)
        if name:
            authors.append(name)
    journals = item.get("container-title") or [""]
    issued = (item.get("issued") or {}).get("date-parts") or [[None]]
    year = issued[0][0]
    if not isinstance(year, int):
        raise ValueError("work has no publication year")
    refs = [r["DOI"].strip().lower() for r in item.get("reference") or [] if r.get("DOI")]
    return Article(doi, _clean(titles[0]), authors, _clean(journals[0]), year, _clean(item.get("abstract", "")), refs)


def parse_works(items: list) -> tuple:
    """Parse many works. Returns (articles, errors) so one bad record does not stop an import."""
    ok, errors = [], []
    for i, item in enumerate(items):
        try:
            ok.append(parse_work(item))
        except ValueError as e:
            errors.append({"index": i, "error": str(e)})
    return ok, errors
