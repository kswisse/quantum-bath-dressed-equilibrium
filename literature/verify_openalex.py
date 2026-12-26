"""Verify remaining DOI metadata through OpenAlex (low-rate, cached)."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAILTO = "research@example.org"


def fetch(url: str, tries: int = 4):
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
            time.sleep(2.0 * (attempt + 1))
    raise last


def summarize(item: dict) -> dict:
    authors = []
    for a in item.get("authorships", []) or []:
        authors.append(a.get("author", {}).get("display_name", ""))
    loc = item.get("primary_location") or {}
    src = loc.get("source") or {}
    biblio = item.get("biblio") or {}
    return {
        "doi": (item.get("doi") or "").replace("https://doi.org/", ""),
        "title": item.get("title"),
        "authors": authors,
        "journal": src.get("display_name"),
        "volume": biblio.get("volume"),
        "issue": biblio.get("issue"),
        "first_page": biblio.get("first_page"),
        "last_page": biblio.get("last_page"),
        "year": item.get("publication_year"),
        "type": item.get("type"),
        "publisher": item.get("host_organization_name"),
        "source": "openalex",
    }


def main():
    raw_path = HERE / "crossref_raw.json"
    out_path = HERE / "openalex_raw.json"
    crossref = json.loads(raw_path.read_text(encoding="utf-8"))
    records = crossref["doi_records"]
    missing = [d for d, r in records.items() if "error" in r]
    if out_path.exists():
        saved = json.loads(out_path.read_text(encoding="utf-8"))
    else:
        saved = {"doi_records": {}, "title_queries": {}}
    for doi in missing:
        if doi in saved["doi_records"] and "error" not in saved["doi_records"][doi]:
            continue
        url = "https://api.openalex.org/works/https://doi.org/" + urllib.parse.quote(doi, safe="")
        try:
            saved["doi_records"][doi] = summarize(fetch(url))
            print("OK  ", doi, "|", saved["doi_records"][doi]["title"])
        except Exception as exc:
            saved["doi_records"][doi] = {"error": repr(exc)}
            print("FAIL", doi, repr(exc))
        out_path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
        time.sleep(0.3)
    for q in crossref.get("title_queries", {}):
        if q in saved["title_queries"] and saved["title_queries"][q] and "error" not in saved["title_queries"][q][0]:
            continue
        url = "https://api.openalex.org/works?per-page=3&search=" + urllib.parse.quote(q)
        try:
            items = fetch(url).get("results", [])
            saved["title_queries"][q] = [summarize(i) for i in items]
            print("QUERY", q[:50], "->", saved["title_queries"][q][0]["title"], saved["title_queries"][q][0]["doi"])
        except Exception as exc:
            saved["title_queries"][q] = [{"error": repr(exc)}]
            print("QFAIL", q[:50], repr(exc))
        out_path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
        time.sleep(0.3)


if __name__ == "__main__":
    main()
