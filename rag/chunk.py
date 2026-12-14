"""Cut every downloaded full text into chunks, in two ways, and store them in the `chunk` table.

Run (inside cris/):  python -m rag.chunk

Running it again replaces the chunks of every paper, so a change in the rules applies to all of them.
"""

import sqlite3
import sys
from pathlib import Path

from rag.chunking import MAX_CHARS, OVERLAP_SENTENCES, fixed_chunks, paragraph_chunks
from rag.extract import extract_paragraphs

DB_PATH = Path("data/cris.db")
SCHEMA_PATH = Path(__file__).with_name("schema.sql")
METHODS = {"fixed": fixed_chunks, "paragraph": paragraph_chunks}
SAMPLE_CHARS = 500


def main() -> int:
    if not DB_PATH.exists():
        print("There is no CRIS database yet. Run load.py first.")
        return 1
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    papers = conn.execute(
        "SELECT paper_id, title, path FROM fulltext WHERE status = 'downloaded' AND path LIKE '%.pdf' ORDER BY paper_id"
    ).fetchall()
    if not papers:
        print("No downloaded PDFs. Run: python -m rag.fulltext 50")
        return 1

    failed = []
    for paper_id, title, path in papers:
        try:
            paragraphs = extract_paragraphs(Path(path))
        except Exception as exc:  # a broken or scanned PDF must not stop the others
            failed.append(f"{paper_id}: {exc}")
            continue
        conn.execute("DELETE FROM chunk WHERE paper_id = ?", (paper_id,))
        for method, cut in METHODS.items():
            for seq, chunk in enumerate(cut(paragraphs), start=1):
                conn.execute(
                    "INSERT INTO chunk (paper_id, method, seq, page_start, page_end, chars, text) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (paper_id, method, seq, chunk.page_start, chunk.page_end, len(chunk.text), chunk.text),
                )
        conn.commit()

    print(f"Papers chunked: {len(papers) - len(failed)} of {len(papers)} (limit {MAX_CHARS} characters, "
          f"overlap {OVERLAP_SENTENCES} sentences)")
    for line in failed:
        print(f"  failed: {line}")
    print()
    for method in METHODS:
        n, avg, low, high = conn.execute(
            "SELECT COUNT(*), AVG(chars), MIN(chars), MAX(chars) FROM chunk WHERE method = ?", (method,)).fetchone()
        print(f"{method:10} {n:5} chunks, average {avg or 0:.0f} characters (shortest {low}, longest {high})")
    sample = conn.execute(
        "SELECT c.method, f.title, c.seq, c.page_start, c.page_end, c.text FROM chunk c JOIN fulltext f ON f.paper_id = c.paper_id "
        "WHERE c.paper_id = (SELECT MIN(paper_id) FROM chunk) AND c.seq = 2 ORDER BY c.method").fetchall()
    for method, title, seq, p1, p2, text in sample:
        print(f"\n--- {method}, chunk {seq} of \"{title}\" (pages {p1}-{p2}):\n{text[:SAMPLE_CHARS]}...")
    conn.close()
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
