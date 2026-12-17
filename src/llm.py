"""The RAG call: retrieve context, build the prompt, stream the answer."""

import logging
from typing import Iterable, List, Optional

import ollama

from src.constants import MAX_CONTEXT_CHARS, OLLAMA_MODEL
from src.embeddings import embed_texts
from src.opensearch import hybrid_search
from src.prompt import build_messages, fit_context
from src.utils import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


def ensure_model_available(model: str = OLLAMA_MODEL) -> None:
    """Pull the chat model on first run so the first question does not fail."""
    names = [entry.get("model", "") or entry.get("name", "") for entry in ollama.list().get("models", [])]
    if model in names:
        return
    logger.info("Model %s not found locally; pulling it", model)
    ollama.pull(model)


def retrieve_context(query: str, top_k: int) -> List[str]:
    """Embed the question and return the text of the best matching chunks."""
    hits = hybrid_search(query, embed_texts([query])[0], top_k=top_k)
    return fit_context([hit["_source"]["text"] for hit in hits], MAX_CONTEXT_CHARS)


def stream_answer(
    query: str,
    use_rag: bool,
    top_k: int,
    temperature: float,
    history: Optional[List[dict]] = None,
) -> Iterable[str]:
    """Yield answer tokens as the local model produces them."""
    context = retrieve_context(query, top_k) if use_rag else []
    messages = build_messages(query, context, history or [])

    response = ollama.chat(
        model=OLLAMA_MODEL,
        messages=messages,
        stream=True,
        options={"temperature": temperature},
    )
    for part in response:
        token = part["message"]["content"]
        if token:
            yield token
