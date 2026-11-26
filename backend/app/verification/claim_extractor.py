"""
Splits a generated answer into individual claims, each tagged with
the citation markers ([1], [2], ...) the LLM attached to it.

This is a simple sentence + regex based splitter to start with.
Swap in an LLM-based claim extractor later if you find it's too
coarse (e.g. a sentence with two separate factual claims).
"""
import re

from app.core.models import Claim

CITATION_PATTERN = re.compile(r"\[(\d+)\]")


def extract_claims(answer: str) -> list[Claim]:
    # naive sentence split; good enough as a first pass
    sentences = re.split(r"(?<=[.!?])\s+", answer.strip())

    claims: list[Claim] = []
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        leading_citations = re.match(r"^((?:\[\d+\]\s*)+)(.*)$", sentence)
        if leading_citations and claims:
            claims[-1].cited_chunk_ids.extend(
                CITATION_PATTERN.findall(leading_citations.group(1))
            )
            sentence = leading_citations.group(2).strip()
            if not sentence:
                continue

        citation_numbers = CITATION_PATTERN.findall(sentence)
        claims.append(Claim(text=sentence, cited_chunk_ids=citation_numbers))
    return claims
