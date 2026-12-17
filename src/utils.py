"""Logging and text helpers shared by the ingestion and retrieval code."""

import logging
import os
import re
from typing import List

from src.constants import CHUNK_OVERLAP, CHUNK_SIZE, LOG_FILE

_logging_ready = False


def setup_logging() -> None:
    """Log to stdout and to LOG_FILE. Safe to call from every module."""
    global _logging_ready
    if _logging_ready:
        return

    log_dir = os.path.dirname(LOG_FILE)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(name)s - %(message)s")
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for handler in (logging.FileHandler(LOG_FILE), logging.StreamHandler()):
        handler.setFormatter(formatter)
        root.addHandler(handler)
    _logging_ready = True


def clean_text(text: str) -> str:
    """Repair words broken across lines and normalise whitespace."""
    text = re.sub(r"(\w+)-\n(\w+)", r"\1\2", text)  # exam-\nple -> example
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)  # single newline -> space
    text = re.sub(r"\n+", "\n", text)  # collapse blank lines
    text = re.sub(r"[ \t]+", " ", text)  # collapse runs of spaces
    return text.strip()


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """Split text into overlapping windows of `chunk_size` words.

    Neighbouring chunks share `overlap` words, so a sentence that falls on a
    boundary is still complete in at least one chunk.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    words = clean_text(text).split()
    if not words:
        return []

    step = chunk_size - overlap
    chunks = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start : start + chunk_size]))
        if start + chunk_size >= len(words):
            break
    return chunks
