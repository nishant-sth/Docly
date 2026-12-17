"""Turns text into vectors with one sentence-transformers model."""

import logging
from typing import List

import streamlit as st
from sentence_transformers import SentenceTransformer

from src.constants import EMBEDDING_MODEL
from src.utils import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


@st.cache_resource(show_spinner=False)
def get_embedding_model() -> SentenceTransformer:
    """Load the model once per process (Streamlit caches it across reruns)."""
    logger.info("Loading embedding model %s", EMBEDDING_MODEL)
    return SentenceTransformer(EMBEDDING_MODEL)


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed a batch of texts into L2-normalised vectors.

    Normalised vectors make the index's cosine space well behaved: every
    vector has length 1, so scores only reflect direction (meaning).
    """
    if not texts:
        return []
    vectors = get_embedding_model().encode(texts, normalize_embeddings=True)
    logger.info("Embedded %s texts", len(texts))
    return vectors.tolist()
