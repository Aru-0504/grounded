import pytest

from app.core.models import Chunk, ScoredChunk
from evaluation import run_eval
from evaluation.metrics.generation_metrics import abstention_accuracy


def test_retrieval_metrics_ignore_expected_abstention_cases():
    dataset = [
        {"question": "answerable", "expected_document": "leave.pdf"},
        {"question": "unanswerable", "expected_abstain": True},
    ]
    chunk = ScoredChunk(
        chunk=Chunk(chunk_id="1", text="leave details", document="leave.pdf"),
        score=1.0,
        source="test",
    )

    result = run_eval.evaluate_configuration(
        "test",
        lambda _question: [chunk],
        dataset,
    )

    assert result["queries"] == 1
    assert result["recall@5"] == 1.0
    assert result["mrr"] == 1.0


def test_generation_metrics_cover_abstention_and_citations(monkeypatch):
    chunk = ScoredChunk(
        chunk=Chunk(
            chunk_id="1",
            text="The limit is 20 dollars.",
            document="reimbursement.pdf",
        ),
        score=1.0,
        source="test",
    )
    dataset = [
        {"question": "answerable", "expected_abstain": False},
        {"question": "unanswerable", "expected_abstain": True},
    ]

    monkeypatch.setattr(run_eval, "is_answerable", lambda chunks: bool(chunks))
    monkeypatch.setattr(
        run_eval,
        "generate_answer",
        lambda _question, _chunks: "The limit is 20 dollars. [1]",
    )
    monkeypatch.setattr(run_eval.settings, "use_llm_claim_extraction", False)
    monkeypatch.setattr(run_eval.settings, "use_llm_verification", False)

    result = run_eval.evaluate_generation(
        dataset,
        lambda question: [chunk] if question == "answerable" else [],
    )

    assert result["abstention_accuracy"] == 1.0
    assert result["citation_correctness"] == 1.0
    assert result["citation_completeness"] == 1.0
    assert result["generated_claims"] == 1


def test_abstention_accuracy_rejects_mismatched_labels():
    with pytest.raises(ValueError, match="equal lengths"):
        abstention_accuracy([True], [True, False])


def test_abstention_accuracy_returns_zero_for_empty_inputs():
    assert abstention_accuracy([], []) == 0.0
