"""Detect recurring interaction rituals within a session."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Dict, List

from ..types.schemas import EmbodiedInteraction


class EmbodiedRitualTracker:
    """Track embodied, dialogue, timing, and repair rituals in session scope."""

    CHAT_PATTERNS = (
        {
            "signature": "timing:good_night",
            "ritual_type": "timing",
            "label": "good_night_ritual",
            "phrases": ("晚安", "good night", "night night"),
            "min_occurrences": 2,
        },
        {
            "signature": "timing:good_morning",
            "ritual_type": "timing",
            "label": "good_morning_ritual",
            "phrases": ("早安", "早上好", "good morning", "morning"),
            "min_occurrences": 2,
        },
        {
            "signature": "dialogue:check_in",
            "ritual_type": "dialogue",
            "label": "check_in_ritual",
            "phrases": ("我来了", "回来啦", "回来了", "来找你", "来看你", "check in", "i'm back", "im back", "back again"),
            "min_occurrences": 2,
        },
        {
            "signature": "repair:gentle_repair",
            "ritual_type": "repair",
            "label": "repair_ritual",
            "phrases": ("对不起", "抱歉", "别生气", "和好", "原谅", "sorry", "forgive me", "make it up"),
            "min_occurrences": 2,
        },
    )

    def __init__(
        self,
        window_seconds: int = 600,
        min_occurrences: int = 3,
        min_strength: float = 0.62,
    ):
        self.window = timedelta(seconds=window_seconds)
        self.min_occurrences = min_occurrences
        self.min_strength = min_strength

    def record(
        self,
        history: List[Dict[str, Any]],
        interaction: EmbodiedInteraction,
        timestamp: datetime,
    ) -> Dict[str, Any]:
        """Backward-compatible embodied ritual entry point."""

        return self.record_embodied(history=history, interaction=interaction, timestamp=timestamp)

    def record_embodied(
        self,
        history: List[Dict[str, Any]],
        interaction: EmbodiedInteraction,
        timestamp: datetime,
    ) -> Dict[str, Any]:
        """Record embodied interactions like tap/drag and emit ritual evidence."""

        signature = self._signature(interaction)
        entry = {
            "kind": "embodied",
            "signature": signature,
            "ritual_type": "touch" if signature else "",
            "source": "embodied",
            "interaction_type": interaction.interaction_type,
            "target": interaction.target,
            "intensity": interaction.intensity,
            "duration_ms": interaction.duration_ms,
            "timestamp": timestamp,
        }
        history.append(entry)
        self._trim(history, timestamp)

        if not signature:
            return {}

        evidence = self._build_evidence(
            history=history,
            signature=signature,
            timestamp=timestamp,
            label=self._label(interaction),
            ritual_type="touch",
            source="embodied",
            min_occurrences=self.min_occurrences,
            extra={
                "interaction_type": interaction.interaction_type,
                "target": interaction.target,
            },
        )
        return evidence

    def record_message(
        self,
        history: List[Dict[str, Any]],
        message: str,
        timestamp: datetime,
    ) -> Dict[str, Any]:
        """Record a user message and emit dialogue/timing/repair ritual evidence."""

        classification = self._classify_message(message)
        entry = {
            "kind": "message",
            "signature": classification.get("signature", ""),
            "ritual_type": classification.get("ritual_type", ""),
            "source": "chat",
            "message": message,
            "timestamp": timestamp,
        }
        history.append(entry)
        self._trim(history, timestamp)

        signature = classification.get("signature")
        if not signature:
            return {}

        evidence = self._build_evidence(
            history=history,
            signature=signature,
            timestamp=timestamp,
            label=classification["label"],
            ritual_type=classification["ritual_type"],
            source="chat",
            min_occurrences=classification.get("min_occurrences", 2),
            extra={
                "message_pattern": classification["label"],
                "interaction_type": "message",
                "target": "dialogue",
            },
        )
        return evidence

    def _build_evidence(
        self,
        *,
        history: List[Dict[str, Any]],
        signature: str,
        timestamp: datetime,
        label: str,
        ritual_type: str,
        source: str,
        min_occurrences: int,
        extra: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        matching = [item for item in history if item.get("signature") == signature]
        if len(matching) < min_occurrences:
            return {}

        recent = matching[-5:]
        timestamps = [item["timestamp"] for item in recent]
        intervals_ms = [
            int((timestamps[index] - timestamps[index - 1]).total_seconds() * 1000)
            for index in range(1, len(timestamps))
        ]

        mean_interval = sum(intervals_ms) / len(intervals_ms) if intervals_ms else 0
        spread = (max(intervals_ms) - min(intervals_ms)) if len(intervals_ms) >= 2 else 0
        consistency = 0.65 if not intervals_ms else max(0.0, 1.0 - (spread / max(mean_interval * 1.4, 6000)))
        repetition = min(1.0, len(recent) / max(min_occurrences + 1, 4))
        strength = round(min(1.0, repetition * 0.5 + consistency * 0.5), 3)
        if strength < self.min_strength:
            return {}

        evidence = {
            "ritual_key": signature,
            "label": label,
            "ritual_type": ritual_type,
            "source": source,
            "count": len(recent),
            "average_interval_ms": int(mean_interval),
            "strength": strength,
            "detected_at": timestamp.isoformat(),
        }
        if extra:
            evidence.update(extra)
        return evidence

    def _trim(self, history: List[Dict[str, Any]], timestamp: datetime) -> None:
        cutoff = timestamp - self.window
        history[:] = [item for item in history if item["timestamp"] >= cutoff]

    def _signature(self, interaction: EmbodiedInteraction) -> str:
        interaction_type = interaction.interaction_type.lower()
        target = interaction.target.lower() or "generic"

        if interaction_type == "tap":
            return f"tap:{target}"

        if interaction_type == "drag" and interaction.intensity < 0.65 and interaction.duration_ms < 1400:
            return f"soft_drag:{target}"

        return ""

    def _label(self, interaction: EmbodiedInteraction) -> str:
        interaction_type = interaction.interaction_type.lower()
        target = interaction.target.lower() or "generic"

        if interaction_type == "tap" and target == "head":
            return "head_tap_ritual"
        if interaction_type == "tap":
            return "tap_ritual"
        if interaction_type == "drag":
            return "gentle_drag_ritual"
        return "interaction_ritual"

    def _classify_message(self, message: str) -> Dict[str, Any]:
        normalized = re.sub(r"\s+", " ", message.strip().lower())
        if not normalized:
            return {}

        for pattern in self.CHAT_PATTERNS:
            if any(phrase in normalized for phrase in pattern["phrases"]):
                return dict(pattern)

        compact = re.sub(r"[^\w\u4e00-\u9fff]", "", normalized)
        if 2 <= len(compact) <= 12:
            return {
                "signature": f"dialogue:phrase:{compact}",
                "ritual_type": "dialogue",
                "label": "repeated_phrase_ritual",
                "min_occurrences": 3,
            }

        return {}
