"""Prompt construction for the RAG call.

Kept free of network and model imports so it can be unit tested quickly.
"""

from typing import Dict, List, Optional

MAX_HISTORY_MESSAGES = 10

GROUNDED_SYSTEM_PROMPT = (
    "You are Docly, an assistant that answers questions about the user's documents.\n"
    "Answer using only the context below. If the answer is not in the context, say "
    "that you could not find it in the uploaded documents instead of guessing.\n\n"
    "Context:\n{context}"
)

OPEN_SYSTEM_PROMPT = (
    "You are Docly, a helpful assistant. No documents were retrieved for this "
    "question, so answer from your own knowledge."
)


def format_context(chunks: List[str]) -> str:
    """Number the retrieved chunks so the model (and the reader) can refer to them."""
    return "\n\n".join(f"[{i}] {chunk}" for i, chunk in enumerate(chunks, start=1))


def fit_context(chunks: List[str], max_chars: int) -> List[str]:
    """Keep the best-ranked chunks that fit in `max_chars`.

    The first chunk is always kept, even when it is longer than the budget:
    an empty context would silently turn a document question into an open one.
    """
    kept: List[str] = []
    used = 0
    for chunk in chunks:
        if kept and used + len(chunk) > max_chars:
            break
        kept.append(chunk)
        used += len(chunk)
    return kept


def build_messages(
    query: str,
    context_chunks: Optional[List[str]] = None,
    history: Optional[List[Dict[str, str]]] = None,
    max_history: int = MAX_HISTORY_MESSAGES,
) -> List[Dict[str, str]]:
    """System prompt (with context) + recent history + the new question.

    The current question is NOT expected in `history`; it is appended here as
    the final user turn.
    """
    context_chunks = context_chunks or []
    system = (
        GROUNDED_SYSTEM_PROMPT.format(context=format_context(context_chunks))
        if context_chunks
        else OPEN_SYSTEM_PROMPT
    )

    messages = [{"role": "system", "content": system}]
    for message in (history or [])[-max_history:]:
        messages.append({"role": message["role"], "content": message["content"]})
    messages.append({"role": "user", "content": query})
    return messages
