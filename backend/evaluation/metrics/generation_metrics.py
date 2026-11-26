"""
Generation-quality metrics: citation correctness/completeness and a
simple abstention-accuracy check. Faithfulness/answer-relevance are
left as TODOs for an LLM-as-judge implementation once the pipeline
is stable -- worth calling out explicitly in your README as future work.
"""


def citation_correctness(verified_flags: list[bool | None]) -> float:
    """Fraction of citations verified as True (excludes None/uncertain)."""
    decided = [f for f in verified_flags if f is not None]
    if not decided:
        return 0.0
    return sum(1 for f in decided if f) / len(decided)


def citation_completeness(num_claims: int, num_cited_claims: int) -> float:
    if num_claims == 0:
        return 0.0
    return num_cited_claims / num_claims


def abstention_accuracy(
    predicted_abstain: list[bool], expected_abstain: list[bool]
) -> float:
    if len(predicted_abstain) != len(expected_abstain):
        raise ValueError("Predicted and expected abstention labels must have equal lengths.")
    if not predicted_abstain:
        return 0.0
    correct = sum(
        predicted == expected
        for predicted, expected in zip(predicted_abstain, expected_abstain)
    )
    return correct / len(predicted_abstain)
