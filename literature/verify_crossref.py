"""Retry failed Crossref lookups with backoff and merge into crossref_raw.json."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAILTO = "research@example.org"


def fetch(url: str, tries: int = 5):
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": f"QBoxLiteratureAudit/1.0 (mailto:{MAILTO})",
                "Accept": "application/json",
            })
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:
            last = exc
            time.sleep(4.0 * (attempt + 1))
    raise last


def summarize(item: dict) -> dict:
    def first(x):
        return x[0] if isinstance(x, list) and x else (x if x else None)
    authors = []
    for a in item.get("author", []) or []:
        name = " ".join(v for v in (a.get("given"), a.get("family")) if v)
        authors.append(name or a.get("name", ""))
    published = item.get("published-print") or item.get("published-online") or item.get("issued") or {}
    parts = published.get("date-parts") or [[None]]
    year = first(parts[0]) if parts and parts[0] else None
    return {
        "doi": item.get("DOI"),
        "title": first(item.get("title")),
        "authors": authors,
        "journal": first(item.get("container-title")),
        "volume": item.get("volume"),
        "issue": item.get("issue"),
        "page": item.get("page"),
        "article_number": item.get("article-number"),
        "year": year,
        "type": item.get("type"),
        "publisher": item.get("publisher"),
    }


def main():
    path = HERE / "crossref_raw.json"
    out = json.loads(path.read_text(encoding="utf-8"))
    records = out["doi_records"]
    for doi, rec in list(records.items()):
        if "error" not in rec:
            continue
        url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="")
        try:
            records[doi] = summarize(fetch(url)["message"])
            print("OK  ", doi, "|", records[doi]["title"])
        except Exception as exc:
            print("FAIL", doi, repr(exc))
        time.sleep(1.0)
    queries = out.get("title_queries", {})
    for q, rec in list(queries.items()):
        if isinstance(rec, list) and rec and "error" not in rec[0]:
            continue
        url = ("https://api.crossref.org/works?rows=3&query.bibliographic="
               + urllib.parse.quote(q))
        try:
            items = fetch(url)["message"]["items"]
            queries[q] = [summarize(i) for i in items]
            print("QUERY", q[:50], "->", queries[q][0]["title"], queries[q][0]["doi"])
        except Exception as exc:
            print("QFAIL", q[:50], repr(exc))
        time.sleep(1.0)
    out["title_queries"] = queries
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    remaining = [d for d, r in records.items() if "error" in r]
    print("Remaining failed DOIs:", remaining)


if __name__ == "__main__":
    main()
