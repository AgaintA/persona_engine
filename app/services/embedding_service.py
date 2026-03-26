"""Lightweight text embedding utilities for hybrid memory retrieval."""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, Iterable, List


class EmbeddingService:
    """Create deterministic sparse embeddings without external dependencies."""

    _TOKEN_PATTERN = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]", re.IGNORECASE)

    def tokenize(self, text: str) -> List[str]:
        if not text:
            return []
        normalized = text.lower()
        tokens = self._TOKEN_PATTERN.findall(normalized)
        return [token for token in tokens if token.strip()]

    def embed_text(self, text: str) -> Dict[str, float]:
        tokens = self.tokenize(text)
        if not tokens:
            return {}

        features: Counter[str] = Counter()
        token_counts = Counter(tokens)

        for token, count in token_counts.items():
            features[f"tok:{token}"] += 1.0 + math.log1p(count)

            if len(token) >= 3 and token.isascii():
                for index in range(len(token) - 2):
                    features[f"tri:{token[index:index + 3]}"] += 0.35

        norm = math.sqrt(sum(value * value for value in features.values()))
        if norm == 0:
            return {}

        return {key: value / norm for key, value in features.items()}

    def cosine_similarity(self, left: Dict[str, float], right: Dict[str, float]) -> float:
        if not left or not right:
            return 0.0

        if len(left) > len(right):
            left, right = right, left

        score = sum(value * right.get(key, 0.0) for key, value in left.items())
        return max(0.0, min(1.0, score))

    def text_similarity(self, left_text: str, right_text: str) -> float:
        return self.cosine_similarity(self.embed_text(left_text), self.embed_text(right_text))

    def merge_text_parts(self, parts: Iterable[str]) -> str:
        return " ".join(part.strip() for part in parts if part and part.strip())
