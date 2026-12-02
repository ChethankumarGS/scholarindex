"""SQL store. SQLite by default. A postgresql:// URL uses PostgreSQL through psycopg2 with the same SQL."""
import json
import sqlite3

from .metadata import Article

SCHEMA = [
    "CREATE TABLE IF NOT EXISTS articles (doi TEXT PRIMARY KEY, title TEXT NOT NULL, authors TEXT NOT NULL, "
    "journal TEXT NOT NULL, year INTEGER NOT NULL, abstract TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS citations (citing TEXT NOT NULL, cited TEXT NOT NULL, PRIMARY KEY (citing, cited))",
]


class Store:
    def __init__(self, url: str = "sqlite:///:memory:"):
        self.postgres = url.startswith("postgres")
        if self.postgres:
            import psycopg2  # imported only when PostgreSQL is used

            self.conn = psycopg2.connect(url)
        else:
            path = url.replace("sqlite:///", "", 1)
            self.conn = sqlite3.connect(path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
        for stmt in SCHEMA:
            self._exec(stmt)
        self.conn.commit()

    def _exec(self, sql: str, params: tuple = ()):
        if self.postgres:
            sql = sql.replace("?", "%s")
        cur = self.conn.cursor()
        cur.execute(sql, params)
        return cur

    def _rows(self, sql: str, params: tuple = ()) -> list:
        cur = self._exec(sql, params)
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def upsert(self, articles: list) -> int:
        for a in articles:
            self._exec("DELETE FROM articles WHERE doi = ?", (a.doi,))
            self._exec(
                "INSERT INTO articles (doi, title, authors, journal, year, abstract) VALUES (?, ?, ?, ?, ?, ?)",
                (a.doi, a.title, json.dumps(a.authors), a.journal, a.year, a.abstract),
            )
            self._exec("DELETE FROM citations WHERE citing = ?", (a.doi,))
            for ref in set(a.references):
                self._exec("INSERT INTO citations (citing, cited) VALUES (?, ?)", (a.doi, ref))
        self.conn.commit()
        return len(articles)

    def _shape(self, row: dict) -> dict:
        row["authors"] = json.loads(row["authors"])
        row["cited_by"] = self._rows("SELECT COUNT(*) AS n FROM citations WHERE cited = ?", (row["doi"],))[0]["n"]
        return row

    def search(self, q: str = "", year_from: int = None, year_to: int = None, journal: str = None,
               limit: int = 50) -> list:
        sql = "SELECT * FROM articles WHERE 1=1"
        params = []
        for term in q.lower().split():
            sql += " AND (LOWER(title) LIKE ? OR LOWER(authors) LIKE ? OR LOWER(abstract) LIKE ?)"
            like = f"%{term}%"
            params += [like, like, like]
        if year_from is not None:
            sql += " AND year >= ?"
            params.append(year_from)
        if year_to is not None:
            sql += " AND year <= ?"
            params.append(year_to)
        if journal:
            sql += " AND journal = ?"
            params.append(journal)
        sql += " ORDER BY year DESC, doi LIMIT ?"
        params.append(limit)
        return [self._shape(r) for r in self._rows(sql, tuple(params))]

    def get(self, doi: str):
        rows = self._rows("SELECT * FROM articles WHERE doi = ?", (doi.lower(),))
        return self._shape(rows[0]) if rows else None

    def cited_by(self, doi: str) -> list:
        rows = self._rows(
            "SELECT a.* FROM articles a JOIN citations c ON c.citing = a.doi WHERE c.cited = ? ORDER BY a.year DESC, a.doi",
            (doi.lower(),),
        )
        return [self._shape(r) for r in rows]

    def journals(self) -> list:
        return [r["journal"] for r in self._rows("SELECT DISTINCT journal FROM articles ORDER BY journal")]

    def all_articles(self) -> list:
        return self._rows("SELECT doi, journal, year FROM articles")
