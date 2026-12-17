"""Logging and text helpers shared by the ingestion and retrieval code."""

import hashlib
import logging
import os
import re

from src.constants import LOG_FILE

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


def sha256_bytes(data: bytes) -> str:
    """Content fingerprint of a file, used to spot duplicate uploads."""
    return hashlib.sha256(data).hexdigest()
