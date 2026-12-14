"""Turn a PDF into clean paragraphs, each with the pages it comes from.

Cleaning: repeated page headers and footers and bare page numbers are dropped, the reference list
is cut off, words hyphenated at a line end are joined, and lines are joined into paragraphs.
"""

import logging
import re
import statistics
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

# pypdf warns about every font it cannot fully decode; the text still comes out, so only real errors are shown
logging.getLogger("pypdf").setLevel(logging.ERROR)

REFERENCES_HEADING = re.compile(r"^(references|bibliography|literature cited|works cited)\s*$", re.IGNORECASE)
PAGE_NUMBER = re.compile(r"^\s*(page\s*)?\d{1,4}\s*$", re.IGNORECASE)
EDGE_LINES = 2  # header/footer candidates: this many lines at the top and the bottom of a page
REPEATED_SHARE = 0.5  # a header/footer appears on at least this share of pages
SHORT_LINE = 0.7  # a line shorter than this share of the usual line length can end a paragraph
LINE_NUMBER_START = re.compile(r"^\d{1,4}\s+(?=\S)")
LINE_NUMBER_END = re.compile(r"(?<=\S)\s+\d{1,4}$")
NUMBERED_SHARE = 0.5  # manuscripts with numbered lines: most lines of a page start or end with a number


@dataclass
class Paragraph:
    text: str
    page_start: int
    page_end: int
    # (character offset in text, page) wherever a new page begins, so each sentence can get its own page
    page_marks: list[tuple[int, int]] = field(default_factory=list)

    def page_at(self, offset: int) -> int:
        page = self.page_start
        for start, number in self.page_marks:
            if start <= offset:
                page = number
        return page


def _page_lines(path: Path) -> list[list[str]]:
    reader = PdfReader(path)
    pages = []
    for page in reader.pages:
        # NFKC turns ligatures such as "ﬁ" into plain letters
        lines = [unicodedata.normalize("NFKC", l).strip() for l in (page.extract_text() or "").splitlines()]
        pages.append([l for l in lines if l])
    return pages


def _drop_line_numbers(pages: list[list[str]]) -> list[list[str]]:
    cleaned = []
    for lines in pages:
        for pattern in (LINE_NUMBER_START, LINE_NUMBER_END):
            numbered = sum(1 for l in lines if pattern.search(l))
            if lines and numbered >= NUMBERED_SHARE * len(lines):
                lines = [pattern.sub("", l) for l in lines]
        cleaned.append(lines)
    return cleaned


def _shape(line: str) -> str:
    """Header/footer lines differ only in their page number, so digits are ignored when comparing."""
    return re.sub(r"\d+", "#", line.lower())


def _drop_headers_and_footers(pages: list[list[str]]) -> list[list[str]]:
    if len(pages) < 3:
        return [[l for l in lines if not PAGE_NUMBER.match(l)] for lines in pages]
    counts = Counter()
    for lines in pages:
        counts.update({_shape(l) for l in lines[:EDGE_LINES] + lines[-EDGE_LINES:]})
    repeated = {shape for shape, n in counts.items() if n >= REPEATED_SHARE * len(pages)}
    cleaned = []
    for lines in pages:
        edges = set(range(min(EDGE_LINES, len(lines)))) | set(range(max(0, len(lines) - EDGE_LINES), len(lines)))
        cleaned.append([l for i, l in enumerate(lines)
                        if not PAGE_NUMBER.match(l) and not (i in edges and _shape(l) in repeated)])
    return cleaned


def _cut_references(pages: list[list[str]]) -> list[list[str]]:
    """Drop everything from the last "References" heading on (the last one, so a table of contents does not count)."""
    last = None
    for p, lines in enumerate(pages):
        for i, line in enumerate(lines):
            if REFERENCES_HEADING.match(line):
                last = (p, i)
    if last is None:
        return pages
    p, i = last
    return pages[:p] + [pages[p][:i]]


def _paragraphs(pages: list[list[str]]) -> list[Paragraph]:
    lengths = [len(l) for lines in pages for l in lines]
    usual = statistics.median(lengths) if lengths else 0
    paragraphs: list[Paragraph] = []
    current, start, marks = "", 1, []
    for page_number, lines in enumerate(pages, start=1):
        for i, line in enumerate(lines):
            if not current:
                current, start, marks = line, page_number, []
            else:
                if i == 0:
                    marks.append((len(current) + 1, page_number))  # this paragraph continues on a new page
                if re.search(r"[A-Za-z]-$", current) and line[:1].islower():
                    current = current[:-1] + line  # "accumu-" + "lation"
                else:
                    current = f"{current} {line}"
            # a short line that ends a sentence usually ends a paragraph
            if line.endswith((".", "?", "!", ":")) and len(line) < SHORT_LINE * usual:
                paragraphs.append(Paragraph(current, start, page_number, marks))
                current = ""
    if current:
        paragraphs.append(Paragraph(current, start, len(pages), marks))
    return paragraphs


def extract_paragraphs(path: Path) -> list[Paragraph]:
    pages = _page_lines(path)
    pages = _drop_line_numbers(pages)
    pages = _drop_headers_and_footers(pages)
    pages = _cut_references(pages)
    return _paragraphs(pages)
