"""Every tunable value for Docly lives here.

Each value can be overridden with an environment variable, so the same code
runs on a laptop (defaults) and in a container (compose `environment:`).
"""

import os


def _env_int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


# --- Embedding model -------------------------------------------------------
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-mpnet-base-v2")
EMBEDDING_DIMENSION = _env_int("EMBEDDING_DIMENSION", 768)

# --- Chunking (counted in embedding-model tokens) --------------------------
# 256 tokens fits the model's 384-token window with room for the overlap and
# keeps a chunk small enough to stay specific in retrieval.
CHUNK_TOKENS = _env_int("CHUNK_TOKENS", 256)
CHUNK_OVERLAP_TOKENS = _env_int("CHUNK_OVERLAP_TOKENS", 32)

# --- Chat model (served by Ollama) -----------------------------------------
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")

# --- Context budget --------------------------------------------------------
# Retrieved chunks are added to the prompt in rank order until this many
# characters would be exceeded. Context size dominates generation latency.
MAX_CONTEXT_CHARS = _env_int("MAX_CONTEXT_CHARS", 8000)

# --- OpenSearch ------------------------------------------------------------
OPENSEARCH_HOST = os.getenv("OPENSEARCH_HOST", "localhost")
OPENSEARCH_PORT = _env_int("OPENSEARCH_PORT", 9200)
OPENSEARCH_INDEX = os.getenv("OPENSEARCH_INDEX", "documents")

# --- Paths -----------------------------------------------------------------
LOG_FILE = os.getenv("LOG_FILE", "logs/app.log")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploaded_files")
INDEX_CONFIG_PATH = os.getenv("INDEX_CONFIG_PATH", "src/index_config.json")
