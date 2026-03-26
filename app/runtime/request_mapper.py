"""Normalize external request payloads into internal turn requests."""

from __future__ import annotations

from typing import Iterable, List, Sequence

from ..types.schemas import ConversationMessage, TurnRequest


class RequestMapper:
    """Map incoming payloads and histories into internal request objects."""

    def __init__(self, history_limit: int = 20):
        self.history_limit = history_limit

    def normalize_history(self, raw_history: Sequence[object] | None) -> List[ConversationMessage]:
        if not raw_history:
            return []

        normalized: List[ConversationMessage] = []
        for item in raw_history:
            if isinstance(item, ConversationMessage):
                normalized.append(item)
                continue

            if isinstance(item, dict):
                role = str(item.get("role", "user"))
                content = str(item.get("content", ""))
                normalized.append(ConversationMessage(role=role, content=content))
                continue

            if hasattr(item, "role") and hasattr(item, "content"):
                normalized.append(
                    ConversationMessage(
                        role=str(getattr(item, "role")),
                        content=str(getattr(item, "content")),
                    )
                )

        return self.trim_history(normalized)

    def trim_history(self, history: Iterable[ConversationMessage]) -> List[ConversationMessage]:
        history_list = list(history)
        if len(history_list) <= self.history_limit:
            return history_list
        return history_list[-self.history_limit :]

    def build_turn_request(
        self,
        agent_id: str,
        user_id: str,
        message: str,
        history: Sequence[ConversationMessage] | None = None,
        debug: bool = False,
        metadata: dict | None = None,
    ) -> TurnRequest:
        return TurnRequest(
            agent_id=agent_id,
            user_id=user_id,
            user_input=message,
            history=self.normalize_history(history),
            debug=debug,
            metadata=metadata or {},
        )

    def extend_history(
        self,
        history: Sequence[ConversationMessage],
        user_message: str,
        assistant_message: str,
    ) -> List[ConversationMessage]:
        extended = list(history) + [
            ConversationMessage(role="user", content=user_message),
            ConversationMessage(role="assistant", content=assistant_message),
        ]
        return self.trim_history(extended)
