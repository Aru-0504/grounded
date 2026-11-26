"""
Thin wrapper around the Anthropic API for grounded generation.
Supports both streaming and non-streaming responses.
"""
from anthropic import Anthropic

from app.config import settings
from app.core.models import ScoredChunk
from app.generation.prompt_builder import SYSTEM_PROMPT, build_user_message

_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic(api_key=settings.anthropic_api_key)
    return _client


def generate_answer(question: str, chunks: list[ScoredChunk]) -> str:
    client = _get_client()
    user_message = build_user_message(question, chunks)

    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    return "".join(
        block.text for block in response.content if block.type == "text"
    )


def generate_answer_stream(question: str, chunks: list[ScoredChunk]):
    """
    Generator that yields chunks of text as they're generated.
    Yields strings for each text delta.
    """
    client = _get_client()
    user_message = build_user_message(question, chunks)

    with client.messages.stream(
        model=settings.anthropic_model,
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    ) as stream:
        for text in stream.text_stream:
            yield text
