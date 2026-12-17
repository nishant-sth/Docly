"""OpenSearch client, the hybrid-search pipeline and the hybrid query itself."""

import logging
from typing import Any, Dict, List

import streamlit as st
from opensearchpy import OpenSearch

from src.constants import OPENSEARCH_HOST, OPENSEARCH_INDEX, OPENSEARCH_PORT
from src.utils import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

SEARCH_PIPELINE = "docly-hybrid-pipeline"

# BM25 scores and kNN scores live on different scales. The normalization
# processor min-max scales each list to 0..1, then the arithmetic mean blends
# them; weights are [BM25, kNN].
PIPELINE_BODY: Dict[str, Any] = {
    "description": "Docly hybrid search: keyword (BM25) + vector (kNN)",
    "phase_results_processors": [
        {
            "normalization-processor": {
                "normalization": {"technique": "min_max"},
                "combination": {
                    "technique": "arithmetic_mean",
                    "parameters": {"weights": [0.3, 0.7]},
                },
            }
        }
    ],
}


@st.cache_resource(show_spinner=False)
def get_opensearch_client() -> OpenSearch:
    """One client per process; it is thread safe and holds a connection pool."""
    logger.info("Connecting to OpenSearch at %s:%s", OPENSEARCH_HOST, OPENSEARCH_PORT)
    return OpenSearch(
        hosts=[{"host": OPENSEARCH_HOST, "port": OPENSEARCH_PORT}],
        http_compress=True,
        timeout=30,
        max_retries=3,
        retry_on_timeout=True,
    )


def ensure_search_pipeline(client: OpenSearch) -> None:
    """Create the hybrid pipeline the first time we see a cluster."""
    try:
        client.transport.perform_request("GET", f"/_search/pipeline/{SEARCH_PIPELINE}")
    except Exception:
        client.transport.perform_request(
            "PUT", f"/_search/pipeline/{SEARCH_PIPELINE}", body=PIPELINE_BODY
        )
        logger.info("Created search pipeline %s", SEARCH_PIPELINE)


def hybrid_search(query_text: str, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
    """Run BM25 and kNN in one request and let the pipeline blend the scores."""
    client = get_opensearch_client()
    body = {
        "_source": {"exclude": ["embedding"]},
        "query": {
            "hybrid": {
                "queries": [
                    {"match": {"text": {"query": query_text}}},
                    {"knn": {"embedding": {"vector": query_vector, "k": top_k}}},
                ]
            }
        },
        "size": top_k,
    }

    try:
        response = client.search(
            index=OPENSEARCH_INDEX, body=body, search_pipeline=SEARCH_PIPELINE
        )
    except Exception as exc:
        # The hybrid query needs the plugin pipeline; if it is missing we still
        # return useful answers from vector search alone.
        logger.warning("Hybrid search failed (%s); falling back to kNN only", exc)
        response = client.search(
            index=OPENSEARCH_INDEX,
            body={
                "_source": {"exclude": ["embedding"]},
                "query": {"knn": {"embedding": {"vector": query_vector, "k": top_k}}},
                "size": top_k,
            },
        )

    hits = response["hits"]["hits"]
    logger.info("Hybrid search for %r returned %s hits", query_text, len(hits))
    return hits
