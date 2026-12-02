import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from scholarindex.app import create_app  # noqa: E402
from scholarindex.metadata import parse_work, parse_works  # noqa: E402
from scholarindex.store import Store  # noqa: E402
from scripts.stats import summarize  # noqa: E402

SAMPLE = json.loads((pathlib.Path(__file__).resolve().parent.parent / "data" / "sample_works.json").read_text())


def test_parse_work_cleans_fields():
    a = parse_work(SAMPLE[1])
    assert a.doi == "10.1000/si.002"
    assert a.authors == ["Maria Silva"]
    assert a.year == 2021
    assert a.references == ["10.1000/si.001"]  # lower-cased


def test_parse_work_strips_html_from_abstract():
    assert parse_work(SAMPLE[0]).abstract == "We study citation graphs and ranking."


def test_parse_works_reports_bad_records():
    ok, errors = parse_works([SAMPLE[0], {"title": ["no doi"]}, {"DOI": "10.1/x", "title": ["t"]}])
    assert len(ok) == 1
    assert [e["index"] for e in errors] == [1, 2]


def make_store():
    s = Store()
    s.upsert(parse_works(SAMPLE)[0])
    return s


def test_search_terms_and_filters():
    s = make_store()
    assert [r["doi"] for r in s.search("citation")] == ["10.1000/si.002", "10.1000/si.001"]
    assert [r["doi"] for r in s.search("", year_from=2022)] == ["10.1000/si.004", "10.1000/si.003"]
    assert [r["doi"] for r in s.search("", journal="Open Data Review", year_to=2022)] == ["10.1000/si.003"]
    assert s.search("citation asha")[0]["doi"] == "10.1000/si.001"


def test_citation_counts_and_cited_by():
    s = make_store()
    assert s.get("10.1000/si.001")["cited_by"] == 2
    assert [r["doi"] for r in s.cited_by("10.1000/si.001")] == ["10.1000/si.003", "10.1000/si.002"]


def test_upsert_replaces_existing_article():
    s = make_store()
    a = parse_work(SAMPLE[0])
    a.title = "New title"
    s.upsert([a])
    assert s.get("10.1000/si.001")["title"] == "New title"
    assert len(s.search("")) == 4


def test_api_endpoints():
    client = TestClient(create_app("sqlite:///:memory:"))
    assert len(client.get("/api/search", params={"q": "ranking"}).json()) == 2
    assert client.get("/api/journals").json() == ["Journal of Synthetic Informatics", "Open Data Review"]
    assert client.get("/api/articles/10.1000/si.001").json()["cited_by"] == 2
    assert len(client.get("/api/articles/10.1000/si.001/cited-by").json()) == 2
    assert client.get("/api/articles/10.9/none").status_code == 404
    r = client.post("/api/ingest", json=[{"DOI": "10.5/new", "title": ["Fresh"], "issued": {"date-parts": [[2024]]}}, {}])
    assert r.json()["added"] == 1 and len(r.json()["errors"]) == 1


def test_pandas_summary():
    df = summarize(make_store().all_articles())
    row = df[(df.journal == "Open Data Review") & (df.year == 2022)]
    assert int(row.articles.iloc[0]) == 1
