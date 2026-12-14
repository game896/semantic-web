"""Find and download open-access full texts (PDF) for the RAG papers listed in rag/papers.txt.

Run (inside cris/):  python -m rag.fulltext 20     (tries up to 20 papers that have no PDF yet)

For every listed paper the first run collects all known PDF links: every OpenAlex location with a PDF,
plus the open-access PDF Semantic Scholar knows of. Downloads try the links in order until one works.
A PDF saved by hand as data/fulltext/<OpenAlex id>.pdf is recognised as downloaded.
PDFs are kept in data/fulltext/ and never committed.
"""

import json
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path

import httpx

DB_PATH = Path("data/cris.db")
SCHEMA_PATH = Path(__file__).with_name("schema.sql")
PAPERS_PATH = Path(__file__).with_name("papers.txt")
PDF_DIR = Path("data/fulltext")

OPENALEX = "https://api.openalex.org"
SEMANTIC_SCHOLAR = "https://api.semanticscholar.org/graph/v1/paper"
BATCH = 50
RETRIES = 3
MAX_PDF_BYTES = 40 * 1024 * 1024
PAUSE_SECONDS = 1.0  # between requests to publishers and Semantic Scholar, to be polite
USER_AGENT = "cris-rag-demo/0.1 (research prototype)"
USAGE = "Navedi koliko radova bez PDF-a najviše treba pokušati, na primer:\n    python -m rag.fulltext 20"


def short_id(url: str | None) -> str:
    return (url or "").rsplit("/", 1)[-1]


def get_json(client: httpx.Client, url: str, params: dict | None = None) -> dict | None:
    """GET a JSON document; None when it does not exist. Waits and retries on rate limits and server errors."""
    for attempt in range(1, RETRIES + 1):
        try:
            response = client.get(url, params=params)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()
        except (httpx.TransportError, httpx.HTTPStatusError) as exc:
            if attempt == RETRIES:
                print(f"  request failed, skipped: {exc}")
                return None
            time.sleep(5 * attempt)
    return None


def listed_papers() -> list[str]:
    lines = PAPERS_PATH.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def semantic_scholar_pdf(client: httpx.Client, doi: str | None) -> str | None:
    if not doi:
        return None
    time.sleep(PAUSE_SECONDS)
    data = get_json(client, f"{SEMANTIC_SCHOLAR}/DOI:{doi}", {"fields": "openAccessPdf"})
    return ((data or {}).get("openAccessPdf") or {}).get("url") or None


def resolve_links(conn: sqlite3.Connection) -> int:
    """Collect title, DOI and every known PDF link for each listed paper that has no fulltext row yet."""
    known = {r[0] for r in conn.execute("SELECT paper_id FROM fulltext")}
    missing = [paper_id for paper_id in listed_papers() if paper_id not in known]
    today = date.today().isoformat()
    headers = {"User-Agent": USER_AGENT}
    with httpx.Client(timeout=60.0, headers=headers) as client:
        for start in range(0, len(missing), BATCH):
            batch = missing[start:start + BATCH]
            data = get_json(client, f"{OPENALEX}/works", {
                "filter": "openalex_id:" + "|".join(batch),
                "per-page": BATCH,
                "select": "id,title,doi,best_oa_location,locations",
            }) or {}
            works = {short_id(w["id"]): w for w in data.get("results", [])}
            for paper_id in batch:
                work = works.get(paper_id, {})
                best = work.get("best_oa_location") or {}
                links = [best.get("pdf_url")] + [loc.get("pdf_url") for loc in work.get("locations") or []]
                doi = (work.get("doi") or "").removeprefix("https://doi.org/") or None
                links.append(semantic_scholar_pdf(client, doi))
                candidates = list(dict.fromkeys(link for link in links if link))  # drop empty and repeated, keep order
                conn.execute(
                    "INSERT OR REPLACE INTO fulltext (paper_id, title, doi, candidates, license, status, checked_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (paper_id, work.get("title"), doi, json.dumps(candidates), best.get("license"),
                     "pending" if candidates else "no_link", today),
                )
                conn.commit()
    return len(missing)


def is_pdf_file(path: Path) -> bool:
    with path.open("rb") as f:
        return f.read(4) == b"%PDF"


def register_existing_files(conn: sqlite3.Connection) -> int:
    """Mark PDFs that are already in data/fulltext (for example saved by hand) as downloaded."""
    found = 0
    for paper_id, status in conn.execute("SELECT paper_id, status FROM fulltext").fetchall():
        path = PDF_DIR / f"{paper_id}.pdf"
        if status != "downloaded" and path.exists() and is_pdf_file(path):
            conn.execute("UPDATE fulltext SET status = 'downloaded', path = ?, error = NULL WHERE paper_id = ?",
                         (path.as_posix(), paper_id))
            found += 1
    conn.commit()
    return found


def fetch_pdf(client: httpx.Client, url: str) -> bytes:
    with client.stream("GET", url) as response:
        if response.status_code != 200:
            raise ValueError(f"HTTP {response.status_code}")
        data = b""
        for chunk in response.iter_bytes():
            data += chunk
            if len(data) > MAX_PDF_BYTES:
                raise ValueError("file too large")
    if not data.startswith(b"%PDF"):
        # publishers often answer with a login or bot-check page instead of the file
        raise ValueError("not a PDF (probably a landing or bot-check page)")
    return data


def download(conn: sqlite3.Connection, limit: int) -> None:
    """Try papers that have links but no file yet (failed ones are tried again), every link in order."""
    rows = conn.execute(
        "SELECT paper_id, candidates FROM fulltext WHERE status IN ('pending', 'failed') LIMIT ?", (limit,)).fetchall()
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    headers = {"User-Agent": USER_AGENT}
    with httpx.Client(timeout=60.0, follow_redirects=True, headers=headers) as client:
        for number, (paper_id, candidates) in enumerate(rows, start=1):
            path = PDF_DIR / f"{paper_id}.pdf"
            errors = []
            for url in json.loads(candidates):
                try:
                    data = fetch_pdf(client, url)
                except (httpx.HTTPError, ValueError) as exc:
                    errors.append(f"{url.split('/')[2]}: {exc}")
                    time.sleep(PAUSE_SECONDS)
                    continue
                tmp = path.with_suffix(".tmp")
                tmp.write_bytes(data)
                tmp.replace(path)
                conn.execute("UPDATE fulltext SET status = 'downloaded', pdf_url = ?, path = ?, error = NULL "
                             "WHERE paper_id = ?", (url, path.as_posix(), paper_id))
                print(f"[{number}/{len(rows)}] {paper_id}: ok from {url.split('/')[2]} ({len(data) // 1024} KB)")
                break
            else:
                conn.execute("UPDATE fulltext SET status = 'failed', error = ? WHERE paper_id = ?",
                             ("; ".join(errors)[:300], paper_id))
                print(f"[{number}/{len(rows)}] {paper_id}: failed ({'; '.join(errors)[:120]})")
            conn.commit()
            time.sleep(PAUSE_SECONDS)


def main() -> int:
    args = sys.argv[1:]
    if len(args) != 1 or not args[0].isdigit() or int(args[0]) < 1:
        print(USAGE)
        return 1
    if not DB_PATH.exists():
        print("There is no CRIS database yet. Run load.py first.")
        return 1
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    checked = resolve_links(conn)
    if checked:
        print(f"Collected PDF links for {checked} papers.")
    registered = register_existing_files(conn)
    if registered:
        print(f"Found {registered} PDFs already in {PDF_DIR}.")
    download(conn, int(args[0]))
    print("\nFull texts:")
    for status, count in conn.execute("SELECT status, COUNT(*) FROM fulltext GROUP BY status ORDER BY 2 DESC"):
        print(f"  {status:11} {count}")
    conn.close()
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
