# Docly — Implementation Guide

> This is the tracking document for rebuilding Docly into a project you can
> **explain line by line**, demo in an interview, and defend under questioning.
> Update the status tables and the progress log at the bottom as you go.

---

## 0. Status board

| Phase | Goal | Status |
|---|---|---|
| **0** | Clean baseline: delete dead code, one config file, tests, honest docs | ✅ Done (2026-12-17) |
| **1** | Ingestion you can explain: token chunking, page numbers, idempotent re-upload | ✅ Done (2026-12-17) |
| **2** | Retrieval you can defend: a small eval set, BM25 vs vector vs hybrid, tuned weights | ✅ Done (2026-12-17) |
| **3** | Better retrieval: cross-encoder reranking, multi-query, MMR | 🚧 In progress — reranking done, multi-query + MMR next |
| **4** | Grounded answers with citations + refusal when the answer isn't in the docs | ⬜ Planned |
| **5** | Evaluation harness: recall@k / MRR + LLM-as-judge faithfulness, run in CI | ⬜ Planned |
| **6** | Production hardening: API layer, health checks, limits, logging, deploy | ⬜ Planned |

Rule of the rebuild: **nothing goes in that you cannot explain.** If a feature
is added and you cannot answer "why does this exist?", it gets removed again.

---

## 1. What Docly does

Upload PDFs → they are parsed, cleaned, split into overlapping chunks, embedded
with a sentence-transformers model and stored in OpenSearch (text + vector) →
you ask a question → the question is embedded, OpenSearch runs BM25 **and** kNN
in one request and blends the scores → the top chunks become the context of a
prompt → a local Ollama model answers from that context, streamed token by token.

Everything runs locally: no API keys, no document leaves the machine.

```
PDF ──► extract text ──► clean ──► chunk (256 tokens, 32 overlap)
                                        │
                                        ├─► embed (all-mpnet-base-v2, 768-d, normalised)
                                        ▼
                              OpenSearch index "documents"
                              { text, embedding, document_name, chunk_index, page }
                                        ▲
question ──► embed ──► hybrid search (BM25 0.5 + kNN 0.5, min-max normalised)
                                        │  20 candidates
                                        ▼
                     cross-encoder rerank (bge-reranker-base) ──► top_k chunks
                                        │
                                        ▼
                     prompt = system + numbered context + history + question
                                        │
                                        ▼
                              Ollama (qwen2.5:3b) ──► streamed answer
```

---

## 2. What Phase 0 removed, and why

The repo had accumulated "learning leftovers": duplicated logic, stale copies,
and flags that no longer matched the code. Deleted or folded in:

| Removed | Why |
|---|---|
| `notebooks/01_*.ipynb`, `notebooks/02_*.ipynb` | Stale copies of the pipeline that had drifted from `src/` (they used `all-MiniLM-L6-v2`, 384 dims — the app uses mpnet, 768). Two sources of truth = guaranteed confusion. |
| `test/env_test.ipynb` | Scratch OCR experiment, not a test. |
| `issues.md` | A 25-item list with 8 marked fixed and no owner. Its open items are now the backlog in §10. |
| `enviroment_setup.md` | Course-workshop setup doc (qwen3:8b, OpenSearch 2.19.2, `build_your_local_RAG_system` paths) that no longer matched the project. Replaced by §5. |
| Duplicated PDF parsing in the upload page | The upload page re-implemented PDF reading while `src/ocr.py` (with OCR fallback) sat unused. Now one path: `src/ocr.py`. |
| `ASSYMETRIC_EMBEDDING` flag + `"passage:"` / `"query:"` prefixes | mpnet is a *symmetric* model; the flag was off, so the code path was dead and misleading. Prefixes belong to e5/bge models — noted in Phase 1 as an exercise. |
| `"dimension": "{{EMBEDDING_DIMENSION}}"` in the JSON | A template string that only worked because Python replaced it. The JSON now holds a real number and the code injects the active model's dimension. |
| Hardcoded `logs/app.log`, `uploaded_files`, `localhost:9200` | Moved to `src/constants.py` with env-var overrides. |
| Repeated `setup_logging()` + logger boilerplate per module | One idempotent function that logs to console *and* file. |

Also fixed while in there (real bugs, not cosmetics):

- `chunk_text` looped forever if `overlap >= chunk_size`, and could emit a
  trailing chunk made only of the overlap. Now guarded and tested.
- The hybrid-search fallback used a `knn` clause **inside** a `bool` query,
  which OpenSearch rejects. Fallback is now a plain kNN query.
- The search pipeline was created with a `GET`-then-`PUT` dance that never
  created it when the `GET` returned falsy. Now: `GET` → on failure `PUT`.
- Chat history was being flattened into one giant user string; it is now a
  proper message list (system / history / user), which is what chat models
  expect and what makes grounding instructions reliable.

---

## 3. The codebase, file by file

If you can explain this table out loud, you can explain the project.

| File | Responsibility | Be able to explain |
|---|---|---|
| `app.py` | Streamlit entry: page config, theme, sidebar, navigation | why the doc count is read once per rerun |
| `pages/upload_document.py` | Upload → extract → chunk → embed → index; list & delete documents | the whole ingestion path, and what happens on a duplicate upload |
| `pages/chatbot.py` | Chat UI, settings, streaming, session history | where history is trimmed and why the current question is not in `history` |
| `src/constants.py` | Every tunable value, each overridable by env var | which knobs change quality vs cost |
| `src/utils.py` | Logging setup, text cleaning, word-window chunking | why overlap exists; what `clean_text` repairs |
| `src/ocr.py` | PDF → one cleaned string per page, OCR fallback per page | when OCR runs and what it costs; why empty pages stay in the list |
| `src/chunking.py` | Token windows via the model tokenizer, each with its page | how a token window becomes text, and how the page is found |
| `src/embeddings.py` | Model loaded once, batch embedding, L2 normalisation | why vectors are normalised |
| `src/index_config.json` | OpenSearch mapping: `text` + `knn_vector` + `keyword` + `chunk_index` + `page` + `source_sha256` | what HNSW `m` / `ef_construction` do |
| `src/opensearch.py` | Client, hybrid pipeline, hybrid query, kNN fallback | how two scores on different scales get combined |
| `src/reranking.py` | Cross-encoder that re-scores the top candidates | bi-encoder vs cross-encoder; why reranking cannot replace retrieval |
| `src/ingestion.py` | Index lifecycle, bulk indexing, delete, list | why ids are `document_name::index` |
| `src/prompt.py` | Pure prompt building (no I/O, unit tested) | grounding instruction, context numbering, history window |
| `src/llm.py` | The RAG call: retrieve → build messages → stream tokens | the full query path in 4 steps |
| `src/theme.py` | CSS + sidebar | — (presentation only) |
| `tests/` | Fast unit tests (chunking, prompt) | `pytest` runs without any service |

**Upload path:** bytes hashed with SHA-256 and checked against the index (same
content under another name is refused) → file saved to `uploaded_files/` →
`extract_pages()` (OCR per page when there is no text layer) → `chunk_pages()`
(256-token windows with 32-token overlap, page recorded per chunk) →
`embed_texts()` (batched, normalised) → `bulk_index_documents()` with ids
`name::i` → index refreshed → page reruns and re-reads the document list from
OpenSearch.

**Query path:** `stream_answer()` → `retrieve_context()` → embed the question →
`hybrid_search()` (BM25 + kNN + normalization pipeline, 20 candidates) →
`rerank()` (cross-encoder re-scores each candidate against the question, keeps
`top_k`) → `build_messages()` (system with numbered context, last 10 messages,
new question) → `ollama.chat(stream=True)` → tokens yielded to the UI.

---

## 4. Design decisions (the "why" you will be asked about)

| Decision | Reason | Trade-off you should name |
|---|---|---|
| **Token-window chunking**, 256 tokens, 32 overlap | the model's limit is tokens, so chunks are sized in the unit that is actually bounded; 256 leaves room for the 384-token window | needs the tokenizer at ingestion time; smaller chunks mean more vectors |
| **Overlap 32 tokens** | a fact cut by a boundary still appears whole in the neighbouring chunk | ~14% more vectors, more storage and search cost |
| **Page number per chunk** | an answer can be traced back to a page in the PDF | a chunk that crosses a page break is attributed to the page it starts on |
| **mpnet-base, 768-d, L2-normalised** | strong general-purpose retrieval quality, runs on CPU, no API cost | 420 MB model, ~22 s to embed a 40-page PDF on CPU |
| **`cosinesimil` + normalised vectors** | with unit vectors, cosine and L2 rank identically; explicit space = no surprises | must re-normalise any new model's output |
| **One index, hybrid query** | keyword and semantic recall different things; BM25 catches names/acronyms, kNN catches paraphrase | needs the normalization pipeline; two scores must be scaled |
| **Weights 0.5 BM25 / 0.5 kNN** | measured best of three settings on the Phase 2 eval set (recall@1 0.75, MRR 0.81) | keyword and vector scores are min-max normalised before blending; the winning weights are one `PUT` away from the default |
| **Cross-encoder rerank of 20 candidates** | the first stage is cheap but order-blind: a cross-encoder reads question and chunk together and is far more precise | ~5.5 s per question on CPU (bge-base) and a 1.1 GB model; it can only reorder what retrieval already found |
| **Grounded system prompt + refusal** | answers must come from the user's documents; saying "not found" beats hallucinating | weaker answers on questions the docs only partly cover |
| **Streaming** | first token in ~1 s feels far better than a 30 s blank screen | harder error handling mid-stream |
| **Last 10 messages of history** | follow-up questions ("and its complexity?") need context | costs prompt tokens; long sessions get truncated, not summarised (Phase 4) |
| **Streamlit, no LangChain** | every step is visible in ~600 lines instead of a framework call stack | you must write and maintain the glue yourself |

Measured on this machine (CPU, `qwen2.5:3b`), 2026-12-17:

```
attention-is-all-you-need.pdf → 39,437 chars → 44 chunks of 256 tokens (768-d)
embed 44 chunks: ~16 s   ·   bulk index: <1 s
hybrid search (top_k=5): ~20 ms
generation with 5 chunks (~9.7k chars of context): ~139 s
generation with no context: a few seconds
```

That last pair is the single most useful number in this project: **context
size dominates latency.** It is the reason Phase 2 adds a context budget and
Phase 3 adds reranking (fewer, better chunks) instead of "just send more".

---

## 5. Running it

### Local (your machine)

```bash
# 1. services
docker run -d --name opensearch -p 9200:9200 \
  -e "discovery.type=single-node" -e "DISABLE_SECURITY_PLUGIN=true" \
  opensearchproject/opensearch:2.19.0

ollama serve &
ollama pull qwen2.5:3b

# 2. app
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py            # http://localhost:8501
```

Tesseract is only needed for scanned PDFs: `brew install tesseract`
(macOS) / `apt install tesseract-ocr` (Debian) / UB-Mannheim installer (Windows).

### Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q          # 14 fast unit tests, no services required
```

### In the Base44 sandbox

The stack (Streamlit + OpenSearch + Ollama, model pre-pulled) is defined in the
environment's compose file; the app is served on port 3000.

```bash
docker compose --project-name app --project-directory "$BASE44_PROJECT_ROOT" \
  -f "$BASE44_CONFIG_ROOT/docker-compose.base44.yml" ps
docker compose ... exec -T web python -m pytest -q
```

### Configuration

Everything in `src/constants.py` is overridable, e.g.
`OPENSEARCH_HOST`, `OPENSEARCH_INDEX`, `OLLAMA_MODEL`, `EMBEDDING_MODEL`,
`EMBEDDING_DIMENSION`, `CHUNK_TOKENS`, `CHUNK_OVERLAP_TOKENS`, `MAX_CONTEXT_CHARS`,
`RERANK_MODEL`, `RERANK_CANDIDATES`, `UPLOAD_DIR`, `LOG_FILE`.

> Changing `EMBEDDING_MODEL`/`EMBEDDING_DIMENSION` requires recreating the index
> (dimension is fixed at index creation). `delete_index()` then re-upload.

---

## 6. Phase plan

Each phase is one focused session. Do the tasks in order, keep tests green,
and fill in the checkpoint answers **in your own words** — that is what turns
the code into interview material.

### Phase 1 — Ingestion you can explain

**Goal:** every chunk carries enough metadata to prove where an answer came from.

Tasks
1. Chunk with the embedding model's tokenizer instead of words
   (`get_embedding_model().tokenizer`), e.g. 256 tokens with 32 overlap. Compare
   chunk counts and retrieval results with the word version.
2. Track page numbers: during extraction, record the character offset where each
   page starts; when chunking, map a chunk's offset to a page. Store `page` in
   `_source` and add it to the mapping.
3. Store `source_sha256` of the file; if the same content is uploaded under a new
   name, warn instead of indexing a duplicate.
4. Optional: support an asymmetric model (e5/bge) by adding `passage:`/`query:`
   prefixes in `ingest` and `retrieve` — and write down *why* those models need it.

Concepts: tokenization, model context window, chunk size vs recall vs latency,
overlap, metadata for attribution, idempotent ingestion.

Checkpoint (answer aloud)
- Why 300 words and not 300 characters, 1000 words, or one page?
- What does overlap protect against, and what does it cost?
- Why does a chunk need a page number?
- What happens if you re-upload the same PDF today? (Trace `document_name::index`.)

Done when: a chunk retrieved for a question can be traced to a page in the PDF,
and re-uploading the same file does not duplicate vectors.

**Phase 1 results (2026-12-17)**

- `src/chunking.py` chunks with the embedding model's tokenizer: 256 tokens,
  32 overlap. A chunk's text is sliced back out of the page-joined document, so
  it is exact, and its page comes from a character offset → page table.
- `src/ocr.py` returns one cleaned string per page (`extract_pages`), keeping
  empty pages so page numbers never shift.
- `page` and `source_sha256` are stored per chunk and in the mapping;
  `find_document_by_sha256()` refuses an upload whose content is already
  indexed under another name.
- Tests: 14 (`tests/test_chunking.py` covers overlap, page attribution, empty
  pages, invalid overlap).

Word vs token chunking on the two sample PDFs:

| Document | Words (300/100) | Tokens (256/32) |
|---|---|---|
| attention-is-all-you-need.pdf (15 pages) | 30 chunks, avg 486 tokens, max 656 | 44 chunks, avg 254, max 259 |
| climate.pdf (28 pages) | 75 chunks, avg 449, max 680 | 101 chunks, avg 256, max 259 |

The word version looked fine and was silently wrong: a 300-word chunk averages
~480 mpnet tokens, well past the 384-token window, so the tail of most chunks
was truncated before embedding while the index still stored the full text.
That mismatch is the argument for token chunking — the chunk is now exactly
what the model sees.

Retrieval check after re-indexing: every top-3 hit's opening text was found on
the page recorded for it (`attention-is-all-you-need.pdf` p.5, p.14, p.15;
`climate.pdf` p.5, p.24, p.27).

---

### Phase 2 — Retrieval you can defend

**Goal:** stop guessing. Replace "0.3/0.7 felt right" with a measured table.

Tasks
1. `eval/questions.jsonl`: 20 questions over the two sample PDFs, each with the
   expected answer and the chunk(s)/page(s) that contain it.
2. `scripts/evaluate_retrieval.py`: for each question and each mode
   (`bm25`, `knn`, `hybrid`) compute **recall@k** and **MRR** at k=1,3,5,10.
3. Tune the pipeline weights ([0.3,0.7], [0.5,0.5], [0.2,0.8]) and keep the table
   in this file (§11).
4. Add a context budget: cap the characters sent to the model
   (`MAX_CONTEXT_CHARS`), and record latency for k = 1, 3, 5, 10.

Concepts: precision/recall@k, MRR, nDCG, BM25 scoring (tf, idf, length
normalisation), HNSW (`m`, `ef_construction`, `ef_search`), min-max vs RRF
fusion, why hybrid helps.

Checkpoint
- Name a query where BM25 wins and one where kNN wins.
- What exactly does `min_max` normalisation do to a list of scores?
- Why might increasing k *lower* answer quality?
- What does recall@5 = 0.8 mean for the user experience?

Done when: `python scripts/evaluate_retrieval.py` prints a table you can paste
into an interview answer, and the default weights are the ones that won.

**Result (2026-12-17):** done — 20 questions, three modes, three weight
settings. Hybrid at 0.5/0.5 is now the default; measured tables and the two
remaining misses are in §11.

---

### Phase 3 — Better retrieval (rerank + query understanding)

**Goal:** retrieve 20 candidates cheaply, then spend compute on the best 5.

Tasks
1. Cross-encoder reranker (`cross-encoder/ms-marco-MiniLM-L-6-v2`) over the top 20
   hybrid hits → keep top 5. Measure the Phase 2 metrics again.
2. Multi-query: ask the LLM for 2–3 paraphrases, retrieve for each, merge with
   **RRF** (reciprocal rank fusion) instead of weighted scores.
3. MMR (maximal marginal relevance) to avoid five near-identical chunks.
4. Record latency per stage; reranking must be worth its milliseconds.

Concepts: bi-encoder vs cross-encoder, RRF, MMR, precision/recall trade-off,
latency budget.

Checkpoint
- Why can a cross-encoder beat a bi-encoder at ranking but not at retrieval?
- When is multi-query worth 3× the retrieval cost?
- What problem does MMR solve?

Done when: metrics from Phase 2 improve, and you can explain *which* change
caused it.

**Phase 3 results — task 1 (reranking), 2026-12-17**

- `src/reranking.py`: `rerank(query, hits, top_n)` scores each
  `(question, chunk)` pair with a cached cross-encoder and keeps the best
  `top_n`; `rank_by_scores()` is the pure ordering step and is unit tested.
- `retrieve_context()` now fetches `RERANK_CANDIDATES` (20) and reranks to
  `top_k`. Settings has a **Rerank results** toggle, so the difference can be
  demoed live.
- The eval harness gained two rows that make the attribution honest:
  `hybrid (20 candidates)` (same depth, no reranking) and `hybrid + rerank`,
  plus per-stage latency. Without the first row, any gain could be blamed on
  fetching 20 instead of 10.

Reranking 20 → 10 candidates, 20 questions:

| mode | recall@1 | recall@3 | recall@5 | recall@10 | MRR |
|---|---|---|---|---|---|
| hybrid (top 10) | 0.75 | 0.85 | 0.90 | 0.90 | 0.81 |
| hybrid (20 candidates, no rerank) | 0.80 | 0.85 | 0.90 | 0.90 | 0.84 |
| **hybrid + rerank (bge-base)** | 0.70 | **0.90** | 0.90 | **1.00** | 0.81 |

Reranker comparison (same candidates, same questions):

| reranker | recall@1 | recall@3 | recall@5 | recall@10 | MRR | ms/query |
|---|---|---|---|---|---|---|
| `ms-marco-MiniLM-L-6-v2` | 0.60 | 0.85 | 0.85 | 0.95 | 0.74 | 829 |
| `ms-marco-MiniLM-L-12-v2` | 0.60 | 0.80 | 0.85 | 0.90 | 0.72 | 1,778 |
| **`BAAI/bge-reranker-base`** | 0.70 | 0.90 | 0.90 | 1.00 | 0.81 | 5,521 |

Stage latency (mean per question, 20 candidates): hybrid search 17 ms,
bge rerank 5,521 ms.

What the numbers say:

- **Only bge-base improved the Phase 2 metrics.** recall@3 0.85 → 0.90 and
  recall@10 0.90 → **1.00**: the two questions Phase 2 could not retrieve at
  all (`attn-02` dmodel = 512, `attn-08` 28.4 BLEU) now reach the top 10. At
  the app's default `top_k = 5` recall is unchanged at 0.90.
- **The MS MARCO MiniLM models lost to the first stage.** They are trained on
  web question–passage pairs and systematically prefer a fluent neighbouring
  passage over the chunk that holds the exact figure; L-12 was both slower and
  worse than L-6, so "bigger" is not "better".
- **recall@1 dipped 0.75 → 0.70 and MRR 0.81 (vs 0.84 for the un-reranked
  20-candidate list).** The metric only counts a chunk containing the verbatim
  evidence phrase. The cross-encoder often puts the adjacent chunk first — e.g.
  for "why is the dot product scaled?" it prefers "we suspect that for large
  values of dk the dot products grow large" over the definition sentence. Both
  answer the question; the phrase-exact metric calls one of them a miss. A
  page-level check (same document + expected page) showed no top-1 gain either
  (0.35 vs 0.35), so the honest statement is: **reranking bought depth, not
  top-1 precision, on this corpus.**
- **The cost is real but small relative to generation:** 5.5 s of rerank on top
  of 17 ms of search, against ~139 s of CPU generation — about 4% of the wait.
  It is worth it when `top_k` is raised; at `top_k = 5` it is neutral.
- Default is bge-base with the toggle on, because it is the configuration that
  never loses a question at k = 10. Set `RERANK_MODEL` to a MiniLM cross-encoder
  for a faster, weaker rerank.

Next in this phase: multi-query with RRF, then MMR to stop near-duplicate
chunks from filling the context.

---

### Phase 4 — Grounded answers with citations

**Goal:** every answer can be checked by the reader, and "I don't know" is a
supported answer.

Tasks
1. Thread chunk metadata (document, page, chunk_index) through retrieval into
   the prompt as `[1] doc.pdf p.4: …`.
2. Instruct the model to cite `[n]` markers; render a "Sources" expander under
   each answer with the cited chunks.
3. Test refusal: ask about something absent from the documents; the answer must
   say it could not find it. Add it to the tests.
4. Handle long conversations: summarise older turns into one system message
   instead of silently dropping them (or document the window clearly).
5. Note the prompt-injection risk: document text is untrusted input.

Concepts: attribution, hallucination vs refusal, context budgeting, prompt
injection, temperature.

Checkpoint
- How do you prove an answer is grounded?
- What do you do when retrieval returns irrelevant chunks?
- Why is refusing better than guessing for a document assistant?

Done when: an answer in the UI shows its sources, and an off-topic question
gets an honest "not in the documents".

---

### Phase 5 — Evaluation harness

**Goal:** make quality regressions visible instead of hoping.

Tasks
1. `scripts/evaluate_answers.py`: for the golden set, judge answers with the local
   model on **faithfulness** (is every claim in the context?) and **relevance**;
   store results as JSON committed to the repo.
2. Split tests: fast unit tests by default, `-m integration` for anything needing
   OpenSearch/Ollama.
3. CI (GitHub Actions): `ruff check` + `pytest -m "not integration"` on every push.
4. Keep a baseline: if a change drops recall@5 or faithfulness by more than X%,
   the PR is red.

Concepts: offline vs online evaluation, LLM-as-judge (and its biases), golden
sets, regression testing for prompts.

Checkpoint
- Why is "the answers look good" not an evaluation?
- What is the failure mode of using the same model as judge?
- What would you log in production to detect a retrieval regression?

Done when: one command prints retrieval + answer metrics, and CI runs the fast half.

---

### Phase 6 — Production hardening

**Goal:** survive a real user who uploads a 200-page scan and asks ten questions.

Tasks
1. Split the pipeline from the UI: a FastAPI service (`POST /ingest`,
   `POST /query`, `GET /health`) with Streamlit as one client. Pydantic models,
   typed responses, streaming via SSE.
2. Limits & validation: max file size, max pages, PDF MIME check, safe filenames
   (no path traversal), per-request timeout on Ollama with a clear error.
3. Health & readiness: OpenSearch ping, Ollama model present, index exists.
4. Structured logs with a request id and per-stage timings (extract / embed /
   search / generate); expose them as metrics.
5. Index operations: snapshot/restore, and a documented re-embedding plan
   (build `documents_v2`, switch alias, delete old) for model upgrades.
6. Deploy: production compose profile (no bind mounts, no dev server), pinned
   image tags, backups, restart policies.

Concepts: liveness vs readiness, SLOs and p95 latency, index aliases and
re-indexing, graceful degradation, secret handling.

Checkpoint
- What does your service do when Ollama is down but OpenSearch is up?
- How do you upgrade the embedding model without downtime?
- Which numbers would you put on a dashboard?

Done when: the app can be restarted, scaled to two replicas, and a model swap
does not lose data.

---

## 7. Interview prep

### 7.1 The 90-second pitch

> "I built Docly, a local document Q&A system: upload a PDF, ask questions, get
> answers grounded in that PDF, with no data leaving the machine. The pipeline is
> classic RAG. Ingestion extracts text, falls back to OCR for scanned pages,
> cleans it, splits it into overlapping 300-word chunks, embeds each chunk with
> mpnet into 768-dim normalised vectors, and indexes text plus vectors in
> OpenSearch. At query time I embed the question and run a hybrid search — BM25
> for keywords, kNN for meaning — in a single OpenSearch request, with a
> normalisation pipeline that min-max scales both score lists and blends them
> 0.5/0.5. I fetch 20 candidates and rerank them with a cross-encoder, which
> took recall@10 from 0.90 to 1.00 on my eval set. The top chunks become numbered context in a system prompt that tells
> the model to answer only from that context, and a local qwen2.5:3b model
> streams the answer. I kept it framework-free so every step is visible, and I'm
> building an evaluation set with recall@k and MRR so the retrieval choices are
> measured, not guessed."

Then stop. Let them pick a thread.

### 7.2 Questions you should be able to answer

**RAG fundamentals**
1. *What problem does RAG solve?* The model's weights are frozen and unknown;
   RAG injects fresh, private, citable knowledge at query time instead of
   fine-tuning, so answers can change with the documents and be traced.
2. *RAG vs fine-tuning?* Fine-tuning changes behaviour/style and is expensive to
   refresh; RAG changes knowledge and is refreshable per document. Most
   "answer from my documents" needs are RAG.
3. *Where does RAG fail?* Bad chunking (a fact split in two), retrieval misses
   (vocabulary gap), too much irrelevant context (distraction, latency), and the
   model ignoring context (weak grounding instruction).

**Ingestion / chunking**
4. *Why chunk at all?* Embedding models have a token window, and a single vector
   for a whole document averages away meaning. Small chunks = precise retrieval,
   less context per hit; large chunks = more context, blurrier vectors.
5. *Why overlap?* A sentence or fact cut by a boundary is still intact in the
   neighbouring chunk. Cost: duplicated content, more vectors.
6. *Why clean text first?* PDF extraction yields hyphenated line breaks, ragged
   whitespace and page furniture; that noise ends up in embeddings and in the
   prompt.
7. *When do you OCR?* Only when a page has no text layer — OCR is slow and
   error-prone, so it is a fallback, not the default.

**Embeddings / index**
8. *Why this model?* `all-mpnet-base-v2` is a strong general-purpose retrieval
   model, 768-d, CPU-friendly, no API cost. Alternatives: MiniLM (faster, 384-d,
   slightly weaker), bge/e5 (need query/passage prefixes).
9. *Cosine vs dot product vs L2?* With unit-length vectors all three rank
   identically; I normalise on the way in and declare `cosinesimil`, so the
   space is explicit.
10. *What is HNSW?* A graph-based approximate nearest-neighbour index. `m`
    controls graph connectivity, `ef_construction` build-time search width,
    `ef_search` query-time accuracy/latency. Approximate = may miss a true
    neighbour; exact search does not scale.

**Retrieval**
11. *Why hybrid?* BM25 wins on exact terms, names, numbers, acronyms; kNN wins on
    paraphrase. Documents contain both.
12. *How do you combine two score lists?* Here: OpenSearch's normalization
    processor min-max scales each list to 0..1 then takes the weighted arithmetic
    mean. The alternative is rank-based fusion (RRF), which is scale-free.
13. *How do you pick the weights / k?* Measure: recall@k and MRR over a golden
    question set. That is Phase 2 — the honest answer today is "defaults, and
    that is the next thing I fix".
14. *Why not just send 20 chunks?* Latency and distraction. I measured ~139 s for
    5 chunks of ~2k chars on CPU versus seconds without context; irrelevant
    chunks also dilute the answer.

**Generation**
15. *How do you stop hallucination?* Grounding instruction ("answer only from the
    context, say you could not find it otherwise"), numbered chunks so claims can
    be cited, low temperature, and an explicit refusal test.
16. *Why a message list instead of one big prompt string?* Chat models are trained
    on role-separated turns; the system role carries the grounding rules more
    reliably, and history stays structurally separate from the current question.
17. *Why stream?* Perceived latency. The total time is the same, but the first
    token arrives in about a second.
18. *What happens on a follow-up question?* The last 10 messages are sent as
    history so pronouns and ellipses resolve, and the new question is appended as
    the final user turn (it is deliberately not duplicated in history).

**Production**
19. *What breaks at scale?* Ingestion becomes a queue job (embedding is CPU
    bound), the index needs shards/replicas and snapshots, generation needs
    GPU or a hosted model, and you need per-stage latency metrics to know which
    one to fix first.
20. *Security?* Uploads are untrusted: size/page limits, MIME validation, safe
    filenames. Document text is also untrusted input to the prompt (prompt
    injection), so the model must be told that context is data, not instructions.

### 7.3 Honest framing

Say what is true: you built this to learn RAG, then refactored it into something
you understand end to end. If a specific piece was written with AI help, say so
and explain it — "I used AI assistance for the cleanup, then rewrote and tested
each module; here is how the hybrid pipeline works" is a strong answer.
Never claim a feature you cannot trace. The guide's phases exist so that by the
time you interview, everything in the repo is something you have personally
built, measured, or deliberately kept.

### 7.4 If they ask "what would you improve next?"

Pick from the phase plan and give a reason tied to a measurement:
"I benchmarked three cross-encoder rerankers. Only bge-base beat my hybrid
baseline — recall@10 went from 0.90 to 1.00 and it recovered the two table
questions I was missing, but top-1 did not improve. So the next fix is query
understanding (multi-query with RRF) and MMR, not a bigger reranker."
That sentence is worth more than any feature list.

---

## 8. Resume material

Pick 3–4, keep them truthful, and be ready to defend every number.

- Built a local, privacy-preserving RAG document assistant (Python, Streamlit,
  OpenSearch, Ollama) with a fully visible pipeline: OCR-aware PDF ingestion,
  overlapping chunking, 768-d embeddings, hybrid BM25 + kNN retrieval.
- Implemented hybrid retrieval in OpenSearch using a normalization pipeline that
  min-max scales keyword and vector scores before weighted fusion, with a kNN
  fallback when the pipeline is unavailable.
- Engineered grounded generation: numbered context, refusal on out-of-scope
  questions, streamed responses, bounded conversation history.
- Measured context-size impact on latency (5 chunks ≈ 9.7k chars → ~139 s on CPU
  vs seconds without context) and used it to justify reranking + context budgets.
- Added a pytest suite for chunking and prompt construction; kept configuration
  environment-driven so the same code runs locally and in Docker.

**Demo script (2 minutes):** upload `data/attention-is-all-you-need.pdf` →
ask "What is scaled dot-product attention?" → show the grounded answer →
ask something not in the document → show the refusal → open Settings, disable
RAG → show the difference → show `pytest -q`.

---

## 9. Backlog (triaged from the old `issues.md`)

| Item | Phase |
|---|---|
| Token-based chunking instead of word windows | 1 |
| Page numbers / provenance per chunk | 1 |
| Duplicate detection by content hash | 1 |
| Upload limits (size, pages, MIME, safe filenames) | 6 |
| Health/readiness endpoint for OpenSearch + Ollama | 6 |
| Unbounded `chat_history` growth in session state | 4 |
| Retrieval quality unmeasured (weights, k) | 2 |
| `pdf2image`/Poppler not used; `requests` unused in requirements | cleanup (needs image rebuild) |
| `PyPDF2` is deprecated → migrate to `pypdf` | cleanup |
| No CI (lint + tests) | 5 |

---

## 10. Progress log

**2026-12-17 — Phase 0 complete**
- Deleted `notebooks/`, `test/`, `issues.md`, `enviroment_setup.md`.
- Rebuilt the pipeline modules around one config file (`src/constants.py`),
  one PDF path (`src/ocr.py`), one prompt builder (`src/prompt.py`).
- Fixed: chunking infinite-loop/trailing-duplicate bug, invalid kNN-in-bool
  fallback query, pipeline creation logic, duplicated chat history in prompts.
- Added 11 unit tests (`pytest -q` → 11 passed).
- Verified end to end: `attention-is-all-you-need.pdf` → 39,451 chars →
  30 chunks → indexed → hybrid search top_k=5 → grounded answer quoting the
  paper's definition of scaled dot-product attention (~139 s on CPU).

**2026-12-17 — Phase 1 complete**
- Replaced word chunking with model-token chunking (`src/chunking.py`):
  256 tokens, 32 overlap, exact text, page per chunk.
- `src/ocr.py` now returns cleaned text per page; empty pages keep their slot.
- Added `page` and `source_sha256` to the index mapping and to every chunk;
  duplicate content under a new name is refused before embedding.
- Added `tests/test_chunking.py`; suite is now 14 tests (`pytest -q` → 14 passed).
- Re-indexed both sample PDFs (44 + 101 chunks) and confirmed each top-3 hit's
  opening text appears on its recorded page.

**2026-12-17 — Phase 2 complete**
- Added `eval/questions.jsonl`: 20 questions (10 per sample PDF), each with the
  expected answer, its page and a verbatim evidence phrase; every phrase was
  checked against the extracted page text before use.
- Added `scripts/evaluate_retrieval.py`: recall@1/3/5/10 + MRR for BM25, kNN and
  hybrid, a weight sweep over three settings, and search latency per k.
- Tuned the blend from 0.3/0.7 to **0.5/0.5** (recall@1 0.65 → 0.75, MRR
  0.76 → 0.81). `ensure_search_pipeline` now rewrites cluster state when the
  weights in code change, so the default is not silently stale.
- Added the context budget: `MAX_CONTEXT_CHARS` (8000) trims retrieved chunks in
  rank order via `fit_context`, with two unit tests.
- Suite is now 16 tests; measured numbers are in §11.

**2026-12-17 — Phase 3 started (cross-encoder reranking)**
- Added `src/reranking.py`: cached cross-encoder, `rerank(query, hits, top_n)`,
  and a pure `rank_by_scores()` with 3 unit tests (suite now 19).
- `retrieve_context()` fetches 20 candidates and reranks them to `top_k`;
  Settings has a **Rerank results** toggle.
- Benchmarking three rerankers showed only `BAAI/bge-reranker-base` improved
  the Phase 2 metrics: recall@3 0.85 → 0.90, recall@10 0.90 → **1.00** (both
  Phase 2 misses recovered), recall@5 unchanged, recall@1 0.75 → 0.70. The
  MS MARCO MiniLM models lost to the un-reranked list.
- Cost measured per stage: hybrid search 17 ms, rerank 5.5 s per question on
  CPU — ~4% of a ~139 s generation. Default reranker is bge-base; details and
  the model comparison are in the Phase 3 section.

---

## 11. Retrieval evaluation — measured (Phase 2)

Setup: 20 questions over the two sample PDFs (10 each), 145 indexed chunks of
256 tokens, `all-mpnet-base-v2` embeddings, hybrid query against index
`documents`. A retrieved chunk counts as relevant only when it comes from the
expected document **and contains the question's verbatim evidence phrase** —
stricter than "same page", and it needs no hand-labelled chunk ids.

Run it inside the app container (it needs the index and the embedding model):

```bash
python scripts/evaluate_retrieval.py
```

### Mode comparison

| mode | recall@1 | recall@3 | recall@5 | recall@10 | MRR |
|---|---|---|---|---|---|
| BM25 | 0.75 | 0.85 | 0.85 | 0.90 | 0.81 |
| kNN | 0.60 | 0.85 | 0.85 | 0.90 | 0.71 |
| hybrid | **0.75** | 0.85 | **0.90** | 0.90 | **0.81** |

### Hybrid weight sweep (BM25 / kNN)

| weights | recall@1 | recall@3 | recall@5 | recall@10 | MRR |
|---|---|---|---|---|---|
| 0.3 / 0.7 (old default) | 0.65 | 0.85 | 0.90 | 0.90 | 0.76 |
| **0.5 / 0.5 (new default)** | **0.75** | 0.85 | 0.90 | 0.90 | **0.81** |
| 0.2 / 0.8 | 0.60 | 0.85 | 0.90 | 0.90 | 0.72 |

### Search latency (hybrid, 20 questions)

| top_k | mean ms |
|---|---|
| 1 | 7 |
| 3 | 9 |
| 5 | 11 |
| 10 | 11 |

### What the numbers say

- **Hybrid ≥ either single mode at every k**, and at 0.5/0.5 it matches BM25's
  recall@1 while keeping kNN's semantic reach (recall@5 0.90 vs 0.85). That is
  the measured justification for keeping two retrievers.
- **BM25 wins on exact strings** (numbers, symbols: `Pdrop`, `28.4`, `N= 6`).
  **kNN wins on paraphrases** ("what helps gradients flow" → residual
  connections). Equal weights are the best compromise on this set; a
  keyword-heavy corpus would move the weight back toward BM25.
- **Two questions are missed even at k=10:** `attn-02` (`dmodel = 512`) and
  `attn-08` (28.4 BLEU). Both live in chunks dominated by numbers and table
  fragments: BM25 has no distinctive terms to score and kNN reads them as
  generic architecture prose. This is a *chunking* problem (tables split into
  numeric soup), not a fusion problem — the fix to test in Phase 3 is
  reranking, plus smaller chunks for tables.
- **recall@5 = 0.90** means 18 of 20 questions get a passage containing the
  answer into the five chunks sent to the model; the two misses are answered
  only if the model already knows them, which the grounded prompt forbids. That
  is the honest user-facing consequence.
- **Latency is not the bottleneck** (≈10 ms). Generation is: `MAX_CONTEXT_CHARS`
  now caps context at 8000 characters (~5 chunks) in rank order, so a higher
  `top_k` cannot silently make answers 3× slower.

### Phase 3 — cross-encoder reranking (measured)

`python scripts/evaluate_retrieval.py` now also prints `hybrid (20 candidates)`
(no rerank) and `hybrid + rerank`, plus the rerank stage latency. Reranking
20 → 10 candidates with the default `BAAI/bge-reranker-base`:

| mode | recall@1 | recall@3 | recall@5 | recall@10 | MRR |
|---|---|---|---|---|---|
| hybrid (top 10) | 0.75 | 0.85 | 0.90 | 0.90 | 0.81 |
| hybrid (20 candidates, no rerank) | 0.80 | 0.85 | 0.90 | 0.90 | 0.84 |
| hybrid + rerank | 0.70 | **0.90** | 0.90 | **1.00** | 0.81 |

Latency per question: hybrid search over 20 candidates 17 ms, rerank 5,521 ms.
The full reranker comparison (MiniLM-L-6, MiniLM-L-12, bge-base) and the
interpretation — reranking bought recall depth, not top-1 precision — are in
the Phase 3 section above.
