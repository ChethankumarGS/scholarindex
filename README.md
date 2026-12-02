# ScholarIndex

A small academic publication search and citation index: a FastAPI backend, a SQL store and a React (TypeScript)
search page.

## What it does

* **Parses article metadata** (`scholarindex/metadata.py`). Takes Crossref-style work records (DOI, title, authors,
  journal, year, abstract, reference DOIs), cleans HTML out of abstracts, lower-cases DOIs and reports bad
  records instead of failing the whole import.
* **Fetches real metadata** (`scripts/fetch_crossref.py`) from the public Crossref API with `requests`, saving
  JSON that `POST /api/ingest` accepts.
* **Stores and searches** (`scholarindex/store.py`). Articles and citation edges in SQL. Search matches every
  term against title, authors and abstract, and filters by year range and journal. Each result carries a
  cited-by count.
* **Citation index.** `GET /api/articles/{doi}/cited-by` lists the indexed articles that cite a DOI.
* **REST API:** `/api/search`, `/api/journals`, `/api/articles/{doi}`, `/api/articles/{doi}/cited-by`,
  `POST /api/ingest`.
* **React views** (`web/`): search box, journal and year filters, result table, click a row to see citing articles.
* **pandas** (`scripts/stats.py`): articles per journal and year.

## Run it

```
pip install -r requirements.txt
uvicorn scholarindex.app:app --reload        # sample data, in-memory SQLite
cd web && npm install && npm run dev         # http://localhost:5173
python -m pytest -q
docker compose up --build                    # API with PostgreSQL
```

## Limits

* The sample data in `data/sample_works.json` is 4 synthetic records, not real publications.
* The PostgreSQL path (`DATABASE_URL=postgresql://...`) runs the same SQL through psycopg2. It is not covered by the
  automated tests, which use SQLite.
* Search is substring matching, not a ranked full-text index.
* The citation index only knows citations between articles that were ingested.
* No measurement of lookup time is included, and no claim about it is made.
* No authentication. This is a demo.
