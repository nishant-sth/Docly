"""Split a document into overlapping token windows that remember their page.

Chunks are counted in tokens of the embedding model, not words: the model has
a hard token limit, so a token window is what actually fits in it. Each chunk
also carries the page it starts on, which is what makes an answer traceable
back to the PDF.
"""

from bisect import bisect_right
from dataclasses import dataclass
from typing import Any, List, Tuple

from src.constants import CHUNK_OVERLAP_TOKENS, CHUNK_TOKENS


@dataclass(frozen=True)
class Chunk:
    """One piece of a document, with the page it starts on."""

    text: str
    page: int


def chunk_pages(
    pages: List[str],
    tokenizer: Any,
    chunk_size: int = CHUNK_TOKENS,
    overlap: int = CHUNK_OVERLAP_TOKENS,
) -> List[Chunk]:
    """Split page texts into overlapping token windows.

    `pages[0]` is page 1. Empty pages are skipped but keep their page number.
    Neighbouring chunks share `overlap` tokens, so a sentence on a boundary is
    still complete in at least one chunk.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    text, page_starts = _join_pages(pages)
    if not text:
        return []

    offsets = tokenizer(text, return_offsets_mapping=True, add_special_tokens=False)[
        "offset_mapping"
    ]
    if not offsets:
        return []

    starts = [start for start, _ in page_starts]
    step = chunk_size - overlap
    chunks: List[Chunk] = []
    for start in range(0, len(offsets), step):
        window = offsets[start : start + chunk_size]
        chunk_text = text[window[0][0] : window[-1][1]].strip()
        if chunk_text:
            page = page_starts[bisect_right(starts, window[0][0]) - 1][1]
            chunks.append(Chunk(text=chunk_text, page=page))
        if start + chunk_size >= len(offsets):
            break
    return chunks


def _join_pages(pages: List[str]) -> Tuple[str, List[Tuple[int, int]]]:
    """Join pages into one text and remember where each page starts.

    Returns the text and a list of `(character_offset, page_number)` pairs.
    """
    parts: List[str] = []
    page_starts: List[Tuple[int, int]] = []
    cursor = 0
    for number, page in enumerate(pages, start=1):
        page_text = page.strip()
        if not page_text:
            continue
        if parts:
            parts.append("\n\n")
            cursor += 2
        page_starts.append((cursor, number))
        parts.append(page_text)
        cursor += len(page_text)
    return "".join(parts), page_starts
