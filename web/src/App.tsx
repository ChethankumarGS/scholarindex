import React, { useEffect, useState } from "react";

type Article = {
  doi: string;
  title: string;
  authors: string[];
  journal: string;
  year: number;
  abstract: string;
  cited_by: number;
};

async function get<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) throw new Error(res.statusText);
  return res.json();
}

export default function App() {
  const [q, setQ] = useState("");
  const [journal, setJournal] = useState("");
  const [yearFrom, setYearFrom] = useState("");
  const [yearTo, setYearTo] = useState("");
  const [journals, setJournals] = useState<string[]>([]);
  const [results, setResults] = useState<Article[]>([]);
  const [citing, setCiting] = useState<Article[]>([]);
  const [selected, setSelected] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    get<string[]>("/api/journals").then(setJournals).catch((e) => setError(e.message));
  }, []);

  async function search(e?: React.FormEvent) {
    e?.preventDefault();
    const p = new URLSearchParams();
    if (q) p.set("q", q);
    if (journal) p.set("journal", journal);
    if (yearFrom) p.set("year_from", yearFrom);
    if (yearTo) p.set("year_to", yearTo);
    try {
      setError("");
      setResults(await get<Article[]>("/api/search?" + p.toString()));
      setSelected("");
      setCiting([]);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  useEffect(() => {
    search();
  }, []);

  async function showCiting(doi: string) {
    setSelected(doi);
    setCiting(await get<Article[]>("/api/articles/" + doi + "/cited-by"));
  }

  return (
    <main>
      <h1>ScholarIndex</h1>
      {error && <p className="error" role="alert">{error}</p>}
      <section>
        <form onSubmit={search}>
          <label>Search <input value={q} onChange={(e) => setQ(e.target.value)} /></label>{" "}
          <label>Journal{" "}
            <select value={journal} onChange={(e) => setJournal(e.target.value)}>
              <option value="">All</option>
              {journals.map((j) => <option key={j}>{j}</option>)}
            </select>
          </label>{" "}
          <label>From <input size={4} value={yearFrom} onChange={(e) => setYearFrom(e.target.value)} /></label>{" "}
          <label>To <input size={4} value={yearTo} onChange={(e) => setYearTo(e.target.value)} /></label>{" "}
          <button type="submit">Search</button>
        </form>
      </section>
      <section>
        <table>
          <caption>{results.length} results</caption>
          <thead><tr><th>Title</th><th>Authors</th><th>Journal</th><th>Year</th><th>Cited by</th></tr></thead>
          <tbody>
            {results.map((a) => (
              <tr key={a.doi} className="row" onClick={() => showCiting(a.doi)}>
                <td>{a.title}</td><td>{a.authors.join(", ")}</td><td>{a.journal}</td><td>{a.year}</td><td>{a.cited_by}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      {selected && (
        <section>
          <h2>Cited by ({selected})</h2>
          {citing.length === 0 ? <p>No citing articles in the index.</p> : (
            <ul>{citing.map((a) => <li key={a.doi}>{a.title} ({a.year})</li>)}</ul>
          )}
        </section>
      )}
    </main>
  );
}
