-- Where the full text of each RAG paper (listed in rag/papers.txt) can be found and whether it was downloaded.
-- Independent of the CRIS tables: the RAG papers do not have to be in the `paper` table.
CREATE TABLE IF NOT EXISTS fulltext (
    paper_id   TEXT PRIMARY KEY,           -- OpenAlex id, e.g. W2045968318
    title      TEXT,
    doi        TEXT,
    candidates TEXT NOT NULL DEFAULT '[]', -- JSON list of PDF links to try, best first
    pdf_url    TEXT,                       -- the link the file was downloaded from
    license    TEXT,
    status     TEXT NOT NULL,              -- no_link | pending | downloaded | failed
    error      TEXT,                       -- why the last download attempt failed
    path       TEXT,                       -- local file, e.g. data/fulltext/W123.pdf
    checked_at TEXT NOT NULL
);

-- Pieces of the full texts, cut in two ways side by side so they can be compared for the chatbot.
CREATE TABLE IF NOT EXISTS chunk (
    paper_id   TEXT NOT NULL,     -- OpenAlex id, as in fulltext
    method     TEXT NOT NULL,     -- fixed | paragraph
    seq        INTEGER NOT NULL,  -- order within the paper, from 1
    page_start INTEGER NOT NULL,
    page_end   INTEGER NOT NULL,
    chars      INTEGER NOT NULL,
    text       TEXT NOT NULL,
    PRIMARY KEY (paper_id, method, seq)
);
