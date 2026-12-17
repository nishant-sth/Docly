"""Index lifecycle: create, index chunks, delete documents, list documents."""

import json
import logging
from typing import Any, Dict, List, Optional

from opensearchpy import OpenSearch, helpers

from src.chunking import Chunk
from src.constants import EMBEDDING_DIMENSION, INDEX_CONFIG_PATH, OPENSEARCH_INDEX
from src.opensearch import ensure_search_pipeline, get_opensearch_client
from src.utils import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


def load_index_config() -> Dict[str, Any]:
    """Read the mapping file and inject the dimension of the active model."""
    with open(INDEX_CONFIG_PATH, encoding="utf-8") as config_file:
        config = json.load(config_file)
    config["mappings"]["properties"]["embedding"]["dimension"] = EMBEDDING_DIMENSION
    return config


def create_index(client: Optional[OpenSearch] = None) -> None:
    """Create the index and the hybrid-search pipeline if they do not exist."""
    client = client or get_opensearch_client()
    if not client.indices.exists(index=OPENSEARCH_INDEX):
        client.indices.create(index=OPENSEARCH_INDEX, body=load_index_config())
        logger.info("Created index %s", OPENSEARCH_INDEX)
    ensure_search_pipeline(client)


def delete_index(client: Optional[OpenSearch] = None) -> None:
    client = client or get_opensearch_client()
    if client.indices.exists(index=OPENSEARCH_INDEX):
        client.indices.delete(index=OPENSEARCH_INDEX)
        logger.info("Deleted index %s", OPENSEARCH_INDEX)


def bulk_index_documents(
    chunks: List[Chunk],
    embeddings: List[List[float]],
    document_name: str,
    source_sha256: str,
    client: Optional[OpenSearch] = None,
) -> int:
    """Index every chunk of one document.

    Chunk ids are `document_name::index`, so re-uploading the same file
    overwrites its chunks instead of duplicating them.
    """
    client = client or get_opensearch_client()
    actions = [
        {
            "_index": OPENSEARCH_INDEX,
            "_id": f"{document_name}::{position}",
            "_source": {
                "text": chunk.text,
                "page": chunk.page,
                "embedding": vector,
                "document_name": document_name,
                "chunk_index": position,
                "source_sha256": source_sha256,
            },
        }
        for position, (chunk, vector) in enumerate(zip(chunks, embeddings))
    ]

    indexed, errors = helpers.bulk(client, actions)
    client.indices.refresh(index=OPENSEARCH_INDEX)
    if errors:
        logger.warning("Indexed %s chunks for %s (%s errors)", indexed, document_name, len(errors))
    else:
        logger.info("Indexed %s chunks for %s", indexed, document_name)
    return indexed


def find_document_by_sha256(
    source_sha256: str, client: Optional[OpenSearch] = None
) -> Optional[str]:
    """Name of the indexed document with this exact content, if any."""
    client = client or get_opensearch_client()
    response = client.search(
        index=OPENSEARCH_INDEX,
        body={
            "_source": ["document_name"],
            "size": 1,
            "query": {"term": {"source_sha256": source_sha256}},
        },
    )
    hits = response["hits"]["hits"]
    return hits[0]["_source"]["document_name"] if hits else None


def delete_document(document_name: str, client: Optional[OpenSearch] = None) -> None:
    """Remove every chunk that belongs to one document."""
    client = client or get_opensearch_client()
    client.delete_by_query(
        index=OPENSEARCH_INDEX,
        body={"query": {"term": {"document_name": document_name}}},
    )
    client.indices.refresh(index=OPENSEARCH_INDEX)
    logger.info("Deleted %s from %s", document_name, OPENSEARCH_INDEX)


def list_documents(client: Optional[OpenSearch] = None) -> List[Dict[str, Any]]:
    """Document names currently in the index, with their chunk count."""
    client = client or get_opensearch_client()
    response = client.search(
        index=OPENSEARCH_INDEX,
        body={
            "size": 0,
            "aggs": {"documents": {"terms": {"field": "document_name", "size": 1000}}},
        },
    )
    return [
        {"name": bucket["key"], "chunks": bucket["doc_count"]}
        for bucket in response["aggregations"]["documents"]["buckets"]
    ]
