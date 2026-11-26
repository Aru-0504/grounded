"""
Builds the grounded-generation prompt: numbered context blocks +
strict instructions to only answer from context and cite every claim.
"""
from app.core.models import ScoredChunk

SYSTEM_PROMPT = """You are a careful assistant that answers questions ONLY using \
the provided context documents.

Rules:
1. Answer only using the provided context. Do not use outside knowledge.
2. If the context does not contain enough information to answer, say \
plainly that you cannot verify the answer from the available documents.
3. Every factual claim in your answer must end with a citation marker \
like [1], [2], referencing the numbered context block it came from.
4. Do not fabricate citations. Only cite a block if it actually supports \
the claim.
"""


def build_context_block(chunks: list[ScoredChunk]) -> str:
    blocks = []
    for i, sc in enumerate(chunks, start=1):
        c = sc.chunk
        header = f"[{i}]\nDocument: {c.document}"
        if c.page is not None:
            header += f"\nPage: {c.page}"
        if c.section:
            header += f"\nSection: {c.section}"
        blocks.append(f"{header}\n\n{c.text}")
    return "\n\n---\n\n".join(blocks)


def build_user_message(question: str, chunks: list[ScoredChunk]) -> str:
    context = build_context_block(chunks)
    return f"CONTEXT:\n\n{context}\n\nQUESTION:\n{question}\n\nANSWER:"
