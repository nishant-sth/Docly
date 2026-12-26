# Docly — Private Local AI Document Assistant

Upload PDFs, ask questions, get answers grounded in your own documents. Everything
runs locally — OpenSearch in Docker, the LLM in Ollama — so no document and no
question ever leaves the machine.

This repository is also a **learning project**: the RAG pipeline is written from
scratch, without LangChain or a vector-DB SDK, so every step is visible and
explainable. The rebuild plan, the design decisions and the interview notes live in
[`implementation_guide.md`](implementation_guide.md).

---

## How it works

```mermaid
flowchart LR
    subgraph Ingestion
        PDF[PDF] --> TXT[Text extraction<br/>+ OCR fallback]
        TXT --> CLEAN[Clean]
        CLEAN --> CHUNK[Chunk<br/>256 tokens, 32 overlap]
        CHUNK --> EMB[Embed<br/>mpnet, 768-d]
        EMB --> IDX[(OpenSearch<br/>text + knn_vector)]
    end

    subgraph Query
        Q[Question] --> QEMB[Embed]
        QEMB --> HYB[Hybrid search<br/>BM25 0.5 + kNN 0.5]
        HYB --> CAND[20 candidates]
        CAND --> RERANK[Cross-encoder<br/>rerank]
        RERANK --> CTX[Top-k chunks]
        CTX --> PROMPT[System prompt<br/>numbered context + history]
        PROMPT --> LLM[Ollama<br/>qwen2.5:3b]
        LLM --> ANS[Streamed answer]
    end

    IDX <--> HYB
```

| Step | What happens |
|---|---|
| 1 | PDF is saved, text is extracted page by page (OCR when a page has no text layer) |
| 2 | Text is cleaned and split into overlapping 256-token chunks (embedding-model tokens), each tagged with its page |
| 3 | Each chunk is embedded with `all-mpnet-base-v2` (768-d, L2-normalised) |
| 4 | Chunks + vectors + `document_name` + `chunk_index` + `page` + `source_sha256` are bulk-indexed; a re-upload of identical content is refused |
| 5 | A question is embedded and searched with **both** BM25 and kNN in one request |
| 6 | OpenSearch's normalization pipeline min-max scales both score lists and blends them 0.5 / 0.5 |
| 7 | The top 20 candidates are re-scored by a cross-encoder (`BAAI/bge-reranker-base`) and only the best `top_k` are kept |
| 8 | The surviving chunks become numbered context in a grounding system prompt |
| 9 | The local model streams the answer token by token |

---

## Tech stack

| Layer | Technology |
|---|---|
| UI | Streamlit (multipage, native navigation) |
| Vector + keyword search | OpenSearch 2.19 (kNN + BM25 + normalization processor) |
| Embeddings | sentence-transformers `all-mpnet-base-v2`, 768-d |
| Reranking | sentence-transformers cross-encoder `BAAI/bge-reranker-base` |
| LLM | Ollama, `qwen2.5:3b` |
| PDF parsing | PyPDF2 + pytesseract OCR fallback |
| Tests | pytest |

---

## Quick start (local)

```bash
# 1. Services
docker run -d --name opensearch -p 9200:9200 \
  -e "discovery.type=single-node" -e "DISABLE_SECURITY_PLUGIN=true" \
  opensearchproject/opensearch:2.19.0

ollama serve &          # or run the Ollama app
ollama pull qwen2.5:3b

# 2. App
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py                                 # http://localhost:8501
```

Tesseract is only needed for scanned PDFs:
`brew install tesseract` (macOS), `apt install tesseract-ocr` (Debian/Ubuntu),
or the [UB-Mannheim installer](https://github.com/UB-Mannheim/tesseract/wiki) (Windows).

Sample documents for a first run are in [`data/`](data).

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

## Retrieval evaluation

[`eval/questions.jsonl`](eval/questions.jsonl) holds 20 questions with their
expected answer, page and a verbatim evidence phrase. The harness reports
recall@k and MRR for BM25, kNN, hybrid and hybrid + cross-encoder rerank, sweeps
the blend weights and measures per-stage latency:

```bash
python scripts/evaluate_retrieval.py
```

Measured results and what they mean are in
[`implementation_guide.md`](implementation_guide.md#11-retrieval-evaluation--measured-phase-2).

---

## Project structure

```
Docly/
├── app.py                    # Entry point: page config, theme, sidebar, navigation
├── pages/
│   ├── chatbot.py            # Chat UI, settings, streaming, session history
│   └── upload_document.py    # Upload → extract → chunk → embed → index; list & delete
├── src/
│   ├── constants.py          # Every tunable value (all env-overridable)
│   ├── ocr.py                # PDF page extraction with OCR fallback
│   ├── chunking.py           # Token windows that remember their page
│   ├── utils.py              # Logging, text cleaning, file fingerprint
│   ├── embeddings.py         # Model loading + batched, normalised embeddings
│   ├── index_config.json     # OpenSearch mapping (text + knn_vector + metadata)
│   ├── opensearch.py         # Client, hybrid-search pipeline, hybrid query
│   ├── reranking.py          # Cross-encoder re-scoring of the candidate list
│   ├── ingestion.py          # Index lifecycle, bulk indexing, delete, list
│   ├── prompt.py             # Prompt building (pure, unit tested)
│   ├── llm.py                # retrieve → build messages → stream answer
│   └── theme.py              # CSS + sidebar (presentation only)
├── tests/                    # Fast unit tests, no services required
├── data/                     # Sample PDFs for demos
└── implementation_guide.md   # Phase plan, design decisions, interview notes
```

## Configuration

All settings live in [`src/constants.py`](src/constants.py) and can be overridden by
environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `EMBEDDING_MODEL` | `sentence-transformers/all-mpnet-base-v2` | embedding model |
| `EMBEDDING_DIMENSION` | `768` | vector size; must match the model **and** the index |
| `CHUNK_TOKENS` / `CHUNK_OVERLAP_TOKENS` | `256` / `32` | tokens per chunk / shared tokens |
| `OLLAMA_MODEL` | `qwen2.5:3b` | chat model |
| `OPENSEARCH_HOST` / `OPENSEARCH_PORT` | `localhost` / `9200` | cluster address |
| `OPENSEARCH_INDEX` | `documents` | index name |
| `MAX_CONTEXT_CHARS` | `8000` | characters of retrieved context sent to the model |
| `RERANK_MODEL` | `BAAI/bge-reranker-base` | cross-encoder used to re-score candidates |
| `RERANK_CANDIDATES` | `20` | candidates fetched before reranking |

Changing the embedding model or dimension requires recreating the index, then
re-uploading the documents.

---

## Documentation

- [`implementation_guide.md`](implementation_guide.md) — what the project does, why
  each decision was made, the phase-by-phase rebuild plan, and interview preparation.

## License

MIT
