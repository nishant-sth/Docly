"""Cross-encoder reranking: score each (question, chunk) pair together.

The bi-encoder embeds the question and the chunk separately, so the two never
meet inside the model. A cross-encoder feeds both through one transformer and
returns a single relevance score — more accurate, but it cannot be precomputed,
so it only runs on the candidates retrieval already found.
"""

import logging
from typing import Any, Dict, List, Sequence

import streamlit as st
from sentence_transformers import CrossEncoder

from src.constants import RERANK_MODEL
from src.utils import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


@st.cache_resource(show_spinner=False)
def get_reranker() -> CrossEncoder:
    """Load the cross-encoder once per process."""
    logger.info("Loading rerank model %s", RERANK_MODEL)
    return CrossEncoder(RERANK_MODEL)


def rank_by_scores(
    hits: Sequence[Dict[str, Any]], scores: Sequence[float], top_n: int
) -> List[Dict[str, Any]]:
    """Pure ranking step: attach scores, sort descending, keep the best `top_n`."""
    ranked = sorted(zip(scores, hits), key=lambda pair: pair[0], reverse=True)
    return [{**hit, "_rerank_score": float(score)} for score, hit in ranked[:top_n]]


def rerank(query: str, hits: List[Dict[str, Any]], top_n: int) -> List[Dict[str, Any]]:
    """Re-score `hits` against the query and return the best `top_n`."""
    if not hits:
        return []
    pairs = [(query, hit["_source"]["text"]) for hit in hits]
    scores = get_reranker().predict(pairs)
    reranked = rank_by_scores(hits, scores, top_n)
    logger.info("Reranked %s candidates down to %s", len(hits), len(reranked))
    return reranked
