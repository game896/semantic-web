"""Two ways to cut a paper into chunks, neither of which breaks a sentence (unless one sentence alone is too long).

fixed:     sentences are packed one after another up to the size limit, ignoring paragraphs.
paragraph: paragraphs are kept whole and merged up to the limit; a paragraph longer than the limit
           is packed by sentences like the fixed method.
Neighbouring chunks share their last sentences (overlap), so a boundary never strips a sentence of its context.
"""

import re
from dataclasses import dataclass

from rag.extract import Paragraph

MAX_CHARS = 4000  # about 1000 tokens
OVERLAP_SENTENCES = 2

# words after which a full stop does not end a sentence
ABBREVIATIONS = {"e.g", "i.e", "al", "fig", "figs", "eq", "eqs", "vs", "cf", "dr", "no", "pp", "vol", "ch", "sec",
                 "approx", "etc", "resp", "table", "tab", "ref", "refs", "st", "mr", "ms", "prof", "inc", "jr"}
BOUNDARY = re.compile(r"(?<=[.!?])[\"')\]]?\s+(?=[\"'(\[]?[A-Z0-9])")


@dataclass
class Sentence:
    text: str
    page_start: int
    page_end: int


@dataclass
class Chunk:
    text: str
    page_start: int
    page_end: int


def split_sentences(text: str) -> list[str]:
    sentences, start = [], 0
    for match in BOUNDARY.finditer(text):
        candidate = text[start:match.start()].strip()
        last_word = re.sub(r"[^\w.]", "", candidate.rsplit(" ", 1)[-1]).rstrip(".").lower()
        if last_word in ABBREVIATIONS or re.fullmatch(r"[a-z]", last_word):  # "et al." or an initial like "J."
            continue
        sentences.append(candidate)
        start = match.end()
    rest = text[start:].strip()
    if rest:
        sentences.append(rest)
    return sentences


def _sentences(paragraph: Paragraph) -> list[Sentence]:
    """Sentences with the pages they are actually on, found from their position in the paragraph."""
    sentences, cursor = [], 0
    for text in split_sentences(paragraph.text):
        start = paragraph.text.find(text, cursor)
        start = cursor if start < 0 else start
        end = start + len(text)
        sentences.append(Sentence(text, paragraph.page_at(start), paragraph.page_at(max(start, end - 1))))
        cursor = end
    return sentences


def _pieces(sentence: Sentence) -> list[Sentence]:
    """A single sentence longer than the limit (often a table read as text) is the only thing ever cut."""
    if len(sentence.text) <= MAX_CHARS:
        return [sentence]
    return [Sentence(sentence.text[i:i + MAX_CHARS], sentence.page_start, sentence.page_end)
            for i in range(0, len(sentence.text), MAX_CHARS)]


def _chunk(sentences: list[Sentence], joiner: str = " ") -> Chunk:
    return Chunk(joiner.join(s.text for s in sentences), sentences[0].page_start, sentences[-1].page_end)


def pack_sentences(sentences: list[Sentence]) -> list[Chunk]:
    """Add sentences to a chunk until the next one would pass the limit; the next chunk repeats the last ones."""
    chunks: list[Chunk] = []
    current: list[Sentence] = []
    for sentence in (piece for s in sentences for piece in _pieces(s)):
        if current and len(" ".join(s.text for s in current + [sentence])) > MAX_CHARS:
            chunks.append(_chunk(current))
            overlap = current[-OVERLAP_SENTENCES:]
            fits = len(" ".join(s.text for s in overlap + [sentence])) <= MAX_CHARS
            current = overlap if fits else []
        current.append(sentence)
    if current:
        chunks.append(_chunk(current))
    return chunks


def fixed_chunks(paragraphs: list[Paragraph]) -> list[Chunk]:
    return pack_sentences([s for p in paragraphs for s in _sentences(p)])


def paragraph_chunks(paragraphs: list[Paragraph]) -> list[Chunk]:
    chunks: list[Chunk] = []
    current: list[Paragraph] = []

    def flush() -> None:
        if current:
            chunks.append(Chunk("\n\n".join(p.text for p in current), current[0].page_start, current[-1].page_end))

    for paragraph in paragraphs:
        if len(paragraph.text) > MAX_CHARS:
            flush()
            current = []
            chunks.extend(pack_sentences(_sentences(paragraph)))
            continue
        if current and len("\n\n".join(p.text for p in current + [paragraph])) > MAX_CHARS:
            flush()
            # carry the last sentences of the finished chunk into the next one, if they fit
            overlap_text = " ".join(split_sentences(current[-1].text)[-OVERLAP_SENTENCES:])
            overlap = Paragraph(overlap_text, current[-1].page_end, current[-1].page_end)
            fits = len(overlap_text) + 2 + len(paragraph.text) <= MAX_CHARS
            current = [overlap] if fits else []
        current.append(paragraph)
    flush()
    return chunks
