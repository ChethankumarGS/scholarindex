import json
import os
import pathlib

from typing import Any, List

from fastapi import Body, FastAPI, HTTPException

from .metadata import parse_works
from .store import Store

SAMPLE = pathlib.Path(__file__).resolve().parent.parent / "data" / "sample_works.json"


def create_app(db_url: str = None, load_sample: bool = True) -> FastAPI:
    store = Store(db_url or os.environ.get("DATABASE_URL", "sqlite:///:memory:"))
    if load_sample and SAMPLE.exists():
        articles, _ = parse_works(json.loads(SAMPLE.read_text(encoding="utf-8")))
        store.upsert(articles)
    app = FastAPI(title="ScholarIndex")

    @app.get("/api/search")
    def search(q: str = "", year_from: int = None, year_to: int = None, journal: str = None):
        return store.search(q, year_from, year_to, journal)

    @app.get("/api/journals")
    def journals():
        return store.journals()

    @app.get("/api/articles/{doi:path}/cited-by")
    def cited_by(doi: str):
        return store.cited_by(doi)

    @app.get("/api/articles/{doi:path}")
    def article(doi: str):
        found = store.get(doi)
        if not found:
            raise HTTPException(status_code=404, detail="no such article")
        return found

    @app.post("/api/ingest")
    def ingest(items: List[Any] = Body(...)):
        articles, errors = parse_works(items)
        store.upsert(articles)
        return {"added": len(articles), "errors": errors}

    return app


app = create_app()
