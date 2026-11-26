"""
Runs the eval dataset through dense-only, BM25-only, hybrid, and
hybrid+reranked configurations, and prints a comparison table.
This is what turns "it works" into an actual experiment for your README.

Usage: python -m evaluation.run_eval
"""
import argparse
import json
import os
from collections.abc import Callable

from app.config import settings
from app.core.models import ScoredChunk
from app.generation.abstention import is_answerable
from app.generation.llm_client import generate_answer
from app.retrieval.bm25_retriever import bm25_search
from app.retrieval.dense_retriever import dense_search
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.reranker import rerank
from app.verification.claim_extractor import extract_claims
from app.verification.citation_verifier import verify_claims
from app.verification.llm_claim_extractor import extract_claims_with_llm
from app.verification.llm_verifier import verify_claims_with_llm
from evaluation.metrics.generation_metrics import (
    abstention_accuracy,
    citation_completeness,
    citation_correctness,
)
from evaluation.metrics.retrieval_metrics import (
    mean_reciprocal_rank,
    ndcg_at_k,
    recall_at_k,
)

DATASET_PATH = os.path.join(os.path.dirname(__file__), "datasets", "qa_pairs.json")


def load_dataset() -> list[dict]:
    with open(DATASET_PATH) as f:
        return json.load(f)


def hybrid(query: str) -> list[ScoredChunk]:
    dense = dense_search(query)
    bm25 = bm25_search(query)
    return reciprocal_rank_fusion([dense, bm25])


def hybrid_reranked(query: str) -> list[ScoredChunk]:
    return rerank(query, hybrid(query))


def evaluate_configuration(
    name: str,
    retrieve_fn: Callable[[str], list[ScoredChunk]],
    dataset: list[dict],
    k: int = 5,
) -> dict:
    recalls, mrrs, ndcgs = [], [], []

    answerable_items = [
        item for item in dataset if not item.get("expected_abstain", False)
    ]
    for item in answerable_items:
        relevant = {item["expected_document"]}
        results = retrieve_fn(item["question"])
        retrieved_ids = [sc.chunk.document for sc in results]

        recalls.append(recall_at_k(retrieved_ids, relevant, k))
        mrrs.append(mean_reciprocal_rank(retrieved_ids, relevant))
        ndcgs.append(ndcg_at_k(retrieved_ids, relevant, k))

    n = len(answerable_items) or 1
    return {
        "config": name,
        f"recall@{k}": sum(recalls) / n,
        "mrr": sum(mrrs) / n,
        f"ndcg@{k}": sum(ndcgs) / n,
        "queries": len(answerable_items),
    }


def evaluate_generation(
    dataset: list[dict],
    retrieve_fn: Callable[[str], list[ScoredChunk]] = hybrid_reranked,
) -> dict:
    predicted_abstain: list[bool] = []
    expected_abstain: list[bool] = []
    verified_flags: list[bool | None] = []
    num_claims = 0
    num_cited_claims = 0

    for item in dataset:
        chunks = retrieve_fn(item["question"])
        should_abstain = item.get("expected_abstain", False)
        expected_abstain.append(should_abstain)

        abstained = not is_answerable(chunks)
        predicted_abstain.append(abstained)
        if abstained:
            continue

        answer = generate_answer(item["question"], chunks)
        claims = (
            extract_claims_with_llm(answer)
            if settings.use_llm_claim_extraction
            else extract_claims(answer)
        )
        citations = (
            verify_claims_with_llm(claims, chunks)
            if settings.use_llm_verification
            else verify_claims(claims, chunks)
        )

        num_claims += len(claims)
        num_cited_claims += sum(
            any(1 <= int(marker) <= len(chunks) for marker in claim.cited_chunk_ids)
            for claim in claims
        )
        verified_flags.extend(citation.verified for citation in citations)

    return {
        "abstention_accuracy": abstention_accuracy(predicted_abstain, expected_abstain),
        "citation_correctness": citation_correctness(verified_flags),
        "citation_completeness": citation_completeness(num_claims, num_cited_claims),
        "queries": len(dataset),
        "generated_claims": num_claims,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate retrieval and answer quality.")
    parser.add_argument(
        "--generation",
        action="store_true",
        help="Also generate answers and measure abstention and citation quality.",
    )
    args = parser.parse_args()

    dataset = load_dataset()
    configs = {
        "dense_only": dense_search,
        "bm25_only": bm25_search,
        "hybrid": hybrid,
        "hybrid_reranked": hybrid_reranked,
    }
    results = [evaluate_configuration(name, fn, dataset) for name, fn in configs.items()]

    print(f"{'Config':<20}{'Recall@5':<12}{'MRR':<10}{'nDCG@5':<10}{'Queries':<10}")
    for r in results:
        print(
            f"{r['config']:<20}{r['recall@5']:<12.3f}{r['mrr']:<10.3f}"
            f"{r['ndcg@5']:<10.3f}{r['queries']:<10}"
        )

    if args.generation:
        generation = evaluate_generation(dataset)
        print("\nGeneration quality (hybrid + reranked)")
        print(f"  Abstention accuracy:   {generation['abstention_accuracy']:.3f}")
        print(f"  Citation correctness:  {generation['citation_correctness']:.3f}")
        print(f"  Citation completeness:{generation['citation_completeness']:>7.3f}")
        print(f"  Generated claims:      {generation['generated_claims']}")


if __name__ == "__main__":
    main()
