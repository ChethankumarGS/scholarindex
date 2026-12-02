"""Fetch works from the public Crossref API and save them as JSON for POST /api/ingest.
Usage: python scripts/fetch_crossref.py "machine learning" 20 out.json
This script needs network access and is not run by the tests."""
import json
import sys

import requests


def fetch(query: str, rows: int = 20) -> list:
    resp = requests.get(
        "https://api.crossref.org/works",
        params={"query": query, "rows": rows, "select": "DOI,title,author,container-title,issued,abstract,reference"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["message"]["items"]


if __name__ == "__main__":
    items = fetch(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 20)
    out = sys.argv[3] if len(sys.argv) > 3 else "works.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(items, f)
    print(f"saved {len(items)} works to {out}")
