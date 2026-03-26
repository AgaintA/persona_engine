"""Audio host utilities for speech playback hints."""

from __future__ import annotations

import re
from typing import Any, Dict


class AudioHost:
    """Build frontend-facing speech intents without coupling to a provider."""

    EMOJI_RE = re.compile(
        "["
        "\U0001F300-\U0001F5FF"
        "\U0001F600-\U0001F64F"
        "\U0001F680-\U0001F6FF"
        "\U0001F700-\U0001F77F"
        "\U0001F780-\U0001F7FF"
        "\U0001F800-\U0001F8FF"
        "\U0001F900-\U0001F9FF"
        "\U0001FA00-\U0001FAFF"
        "\u2600-\u26FF"
        "\u2700-\u27BF"
        "]+",
        flags=re.UNICODE,
    )
    BRACKETED_ACTION_RE = re.compile(
        r"[\(\[\{<\uFF08\u3010\u300C\u300E\u300A][^)\]\}>"
        r"\uFF09\u3011\u300D\u300F\u300B\n]{0,48}"
        r"[\)\]\}>"
        r"\uFF09\u3011\u300D\u300F\u300B]"
    )
    STAR_ACTION_RE = re.compile(r"(?:\*{1,2}|_{1,2}|~{1,2})[^*_~\n]{1,48}(?:\*{1,2}|_{1,2}|~{1,2})")
    ASCII_EMOTICON_RE = re.compile(
        r"(?:(?<=\s)|(?<=[\u3002\uff0c\uff01\uff1f,.!?]))"
        r"(?:[:;=8xX]-?[)(DPpOo/\\|]+|[><^][._-]?[><^]|T[_-]?T|Q[_-]?Q|XD|xD|qwq|QwQ|QAQ|qaq|ovo|OvO|\^_\^|>_<)"
        r"(?=\s|$|[\u3002\uff0c\uff01\uff1f,.!?])",
    )
    SYMBOL_DECORATION_RE = re.compile(r"[`^]+")

    MOOD_STYLE = {
        "calm": {"rate": 0.82, "pitch": 0.98, "volume": 0.92},
        "engaged": {"rate": 0.88, "pitch": 1.03, "volume": 0.98},
        "softened": {"rate": 0.8, "pitch": 1.0, "volume": 0.94},
        "guarded": {"rate": 0.76, "pitch": 0.94, "volume": 0.88},
        "playful": {"rate": 0.92, "pitch": 1.08, "volume": 1.0},
        "reflective": {"rate": 0.76, "pitch": 0.96, "volume": 0.9},
        "heavy": {"rate": 0.72, "pitch": 0.92, "volume": 0.86},
        "neutral": {"rate": 0.84, "pitch": 1.0, "volume": 0.94},
    }

    STAGE_PRIORITY = {
        "init": 1,
        "familiar": 2,
        "bonding": 2,
        "stable_bonding": 3,
        "differentiated_companion": 3,
    }

    def __init__(self, default_provider: str = "browser_speech"):
        self.default_provider = default_provider or "browser_speech"

    def set_default_provider(self, provider: str) -> None:
        self.default_provider = provider or "browser_speech"

    def build_speech_intent(self, profile, response_text: str) -> Dict[str, Any]:
        """Create a provider-agnostic speech intent for the UI layer."""

        text = self._sanitize_text(response_text)
        if not text:
            return {}

        mood = getattr(profile.current_state.mood, "value", str(profile.current_state.mood))
        stage = getattr(profile.relationship.stage, "value", str(profile.relationship.stage))
        style = dict(self.MOOD_STYLE.get(mood, self.MOOD_STYLE["neutral"]))

        return {
            "provider": self.default_provider,
            "text": text,
            "behavior": "replace",
            "priority": self.STAGE_PRIORITY.get(stage, 2),
            "owner_id": profile.agent_id,
            "lang": "zh-CN",
            "voice_hint": {
                "rate": style["rate"],
                "pitch": style["pitch"],
                "volume": style["volume"],
                "mood": mood,
                "stage": stage,
            },
            "chunking": {
                "soft_limit": 72,
                "hard_limit": 120,
            },
            "metadata": {
                "agent_id": profile.agent_id,
                "total_turns": profile.meta.total_turns,
            },
        }

    def _sanitize_text(self, text: str) -> str:
        clean = str(text or "")
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = re.sub(r"\[[^\]\n]{1,48}\]", " ", clean)
        clean = self.BRACKETED_ACTION_RE.sub(" ", clean)
        clean = self.STAR_ACTION_RE.sub(" ", clean)
        clean = self.EMOJI_RE.sub(" ", clean)
        clean = self.ASCII_EMOTICON_RE.sub(" ", clean)
        clean = self.SYMBOL_DECORATION_RE.sub("", clean)
        clean = re.sub(r"(哈哈|呵呵|呜呜|嘿嘿|嘻嘻|哼哼){3,}", r"\1", clean)
        clean = re.sub(r"[!！?？~～]{2,}", "。", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean[:280]
