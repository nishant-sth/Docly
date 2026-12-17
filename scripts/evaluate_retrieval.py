"""Measure retrieval quality: recall@k and MRR for bm25, knn and hybrid.

A retrieved chunk counts as relevant when it comes from the expected document
and contains the question's evidence phrase. That is stricter than "same page"
and needs no hand-labelled chunk ids: the phrase is copied from the page the
answer lives on.

Usage (inside the app container):
    python scripts/evaluate_retrieval.py
"""

import json
import sys
import time
from copy import deepcopy
from pathlib import Path
from statistics import mean

# Running `python scripts/...` puts scripts/ on sys.path, not the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.constants import OPENSEARCH_INDEX  # noqa: E402
from src.embeddings import embed_texts  # noqa: E402
from src.opensearch import PIPELINE_BODY, SEARCH_PIPELINE, get_opensearch_client  # noqa: E402

QUESTIONS_PATH = Path(__file__).resolve().parent.parent / "eval" / "questions.jsonl"
K_VALUES = [1, 3, 5, 10]
WEIGHT_SETS = [(0.3, 0.7), (0.5, 0.5), (0.2, 0.8)]


def load_questions():
    with QUESTIONS_PATH.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def normalise(text: str) -> str:
    return " ".join(text.split()).lower()


def is_relevant(hit, question) -> bool:
    source = hit["_source"]
    return source["document_name"] == question["document"] and normalise(
        question["evidence"]
    ) in normalise(source["text"])


def first_relevant_rank(hits, question):
    for rank, hit in enumerate(hits, start=1):
        if is_relevant(hit, question):
            return rank
    return None


def search(client, mode, query, vector, size, pipeline=SEARCH_PIPELINE):
    body = {"_source": {"exclude": ["embedding"]}, "size": size}
    if mode == "bm25":
        body["query"] = {"match": {"text": query}}
        return client.search(index=OPENSEARCH_INDEX, body=body)["hits"]["hits"]
    if mode == "knn":
        body["query"] = {"knn": {"embedding": {"vector": vector, "k": size}}}
        return client.search(index=OPENSEARCH_INDEX, body=body)["hits"]["hits"]

    body["query"] = {
        "hybrid": {
            "queries": [
                {"match": {"text": query}},
                {"knn": {"embedding": {"vector": vector, "k": size}}},
            ]
        }
    }
    return client.search(
        index=OPENSEARCH_INDEX, body=body, search_pipeline=pipeline
    )["hits"]["hits"]


def evaluate(client, questions, vectors, mode, pipeline=SEARCH_PIPELINE):
    ranks = [
        first_relevant_rank(
            search(client, mode, question["question"], vector, max(K_VALUES), pipeline),
            question,
        )
        for question, vector in zip(questions, vectors)
    ]
    scores = {
        f"recall@{k}": mean(1.0 if rank and rank <= k else 0.0 for rank in ranks)
        for k in K_VALUES
    }
    scores["mrr"] = mean(1.0 / rank if rank else 0.0 for rank in ranks)
    return scores, ranks


def weight_pipeline(client, weights):
    """Create a temporary pipeline for one weight set and return its name."""
    name = f"docly-eval-{weights[0]}-{weights[1]}"
    body = deepcopy(PIPELINE_BODY)
    body["phase_results_processors"][0]["normalization-processor"]["combination"][
        "parameters"
    ]["weights"] = list(weights)
    client.transport.perform_request("PUT", f"/_search/pipeline/{name}", body=body)
    return name


def mean_latency_ms(client, questions, vectors, k):
    start = time.perf_counter()
    for question, vector in zip(questions, vectors):
        search(client, "hybrid", question["question"], vector, k)
    return (time.perf_counter() - start) / len(questions) * 1000


def print_table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for row in rows:
        print("| " + " | ".join(row) + " |")


def main():
    client = get_opensearch_client()
    questions = load_questions()
    vectors = embed_texts([question["question"] for question in questions])
    print(f"{len(questions)} questions, k = {K_VALUES}\n")

    modes = [("bm25", None), ("knn", None), ("hybrid", SEARCH_PIPELINE)]
    rows = []
    for mode, pipeline in modes:
        scores, ranks = evaluate(client, questions, vectors, mode, pipeline)
        rows.append([mode] + [f"{scores[key]:.2f}" for key in scores])
        if mode == "hybrid":
            missed = [q["id"] for q, rank in zip(questions, ranks) if rank is None]
    print("### Retrieval mode comparison")
    print_table(["mode", *scores.keys()], rows)
    print(f"\nHybrid misses in the top {max(K_VALUES)}: {missed or 'none'}")

    print("\n### Hybrid weight sweep (BM25 / kNN)")
    rows = []
    for weights in WEIGHT_SETS:
        scores, _ = evaluate(
            client, questions, vectors, "hybrid", weight_pipeline(client, weights)
        )
        rows.append([f"{weights[0]}/{weights[1]}"] + [f"{scores[key]:.2f}" for key in scores])
    print_table(["weights", *scores.keys()], rows)

    print("\n### Hybrid search latency")
    print_table(
        ["top_k", "mean ms"],
        [[str(k), f"{mean_latency_ms(client, questions, vectors, k):.0f}"] for k in K_VALUES],
    )


if __name__ == "__main__":
    main()
