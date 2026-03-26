"""Semantic retrieval helpers for hybrid memory selection."""

from __future__ import annotations

from typing import Tuple

from ..constants import MEMORY_VECTOR_MIN_SCORE
from ..time_utils import utc_now
from ..types.schemas import InteractionSignal, MemoryItem
from .embedding_service import EmbeddingService


class VectorMemoryEngine:
    """Compute lightweight semantic similarity between a turn and a memory."""

    def __init__(self, embedding_service: EmbeddingService | None = None):
        self.embedding_service = embedding_service or EmbeddingService()

    def build_query_text(self, signal: InteractionSignal) -> str:
        active_shaping = [
            name.replace("_", " ")
            for name, value in signal.shaping_signals.model_dump().items()
            if value >= 0.35
        ]
        return self.embedding_service.merge_text_parts(
            [
                signal.user_input,
                " ".join(signal.semantic_topic),
                signal.emotion.primary,
                " ".join(active_shaping),
            ]
        )

    def build_memory_text(self, memory: MemoryItem) -> str:
        return self.embedding_service.merge_text_parts(
            [
                memory.summary,
                memory.detail,
                " ".join(memory.retrieval_tags),
                memory.type.value.replace("_", " "),
            ]
        )

    def ensure_memory_embedding(self, memory: MemoryItem) -> bool:
        memory_text = self.build_memory_text(memory)
        if memory.embedding_text == memory_text and memory.embedding_vector:
            return False

        memory.embedding_text = memory_text
        memory.embedding_vector = self.embedding_service.embed_text(memory_text)
        memory.embedding_updated_at = utc_now()
        return True

    def score(self, signal: InteractionSignal, memory: MemoryItem) -> Tuple[float, str]:
        query_text = self.build_query_text(signal)
        query_vector = self.embedding_service.embed_text(query_text)
        self.ensure_memory_embedding(memory)
        score = self.embedding_service.cosine_similarity(query_vector, memory.embedding_vector)

        if score < MEMORY_VECTOR_MIN_SCORE:
            return score, "semantic_weak_match"

        if signal.user_input and memory.summary:
            query_lower = signal.user_input.lower()
            summary_lower = memory.summary.lower()
            if query_lower in summary_lower or summary_lower in query_lower:
                return min(1.0, score + 0.08), "semantic_direct_phrase_match"

        return score, "semantic_similarity"
