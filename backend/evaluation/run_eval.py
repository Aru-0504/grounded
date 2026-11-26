"""
Runs the eval dataset through dense-only, BM25-only, hybrid, and
hybrid+reranked configurations, and prints a comparison table.
This is what turns "it works" into an actual experiment for your README.

Usage: python -m evaluation.run_eval
"""
import json
import os

from app.retrieval.bm25_retriever import bm25_search
from app.retrieval.dense_retriever import dense_search
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.reranker import rerank
from evaluation.metrics.retrieval_metrics import (
    mean_reciprocal_rank,
    ndcg_at_k,
    recall_at_k,
)

DATASET_PATH = os.path.join(os.path.dirname(__file__), "datasets", "qa_pairs.json")


def load_dataset() -> list[dict]:
    with open(DATASET_PATH) as f:
        return json.load(f)


def evaluate_configuration(name: str, retrieve_fn, dataset: list[dict], k: int = 5) -> dict:
    recalls, mrrs, ndcgs = [], [], []

    for item in dataset:
        relevant = {item["expected_document"]}
        results = retrieve_fn(item["question"])
        retrieved_ids = [sc.chunk.document for sc in results]

        recalls.append(recall_at_k(retrieved_ids, relevant, k))
        mrrs.append(mean_reciprocal_rank(retrieved_ids, relevant))
        ndcgs.append(ndcg_at_k(retrieved_ids, relevant, k))

    n = len(dataset) or 1
    return {
        "config": name,
        f"recall@{k}": sum(recalls) / n,
        "mrr": sum(mrrs) / n,
        f"ndcg@{k}": sum(ndcgs) / n,
    }


def main() -> None:
    dataset = load_dataset()

    def hybrid(query: str):
        dense = dense_search(query)
        bm25 = bm25_search(query)
        return reciprocal_rank_fusion([dense, bm25])

    def hybrid_reranked(query: str):
        return rerank(query, hybrid(query))

    configs = {
        "dense_only": dense_search,
        "bm25_only": bm25_search,
        "hybrid": hybrid,
        "hybrid_reranked": hybrid_reranked,
    }

    results = [evaluate_configuration(name, fn, dataset) for name, fn in configs.items()]

    print(f"{'Config':<20}{'Recall@5':<12}{'MRR':<10}{'nDCG@5':<10}")
    for r in results:
        print(f"{r['config']:<20}{r['recall@5']:<12.3f}{r['mrr']:<10.3f}{r['ndcg@5']:<10.3f}")


if __name__ == "__main__":
    main()
