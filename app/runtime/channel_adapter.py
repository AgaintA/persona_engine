"""Channel adaptation helpers for runtime session hosting."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ChannelContext:
    """Normalized channel metadata for a session-hosted request."""

    channel_id: str = "api"
    session_id: Optional[str] = None
    client_id: str = "default"
    metadata: Dict[str, Any] = field(default_factory=dict)


class ChannelAdapter:
    """Create stable channel contexts and session keys."""

    def normalize(
        self,
        channel_id: str = "api",
        session_id: Optional[str] = None,
        client_id: str = "default",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ChannelContext:
        return ChannelContext(
            channel_id=channel_id or "api",
            session_id=session_id,
            client_id=client_id or "default",
            metadata=metadata or {},
        )

    def build_session_key(
        self,
        agent_id: str,
        user_id: str,
        context: ChannelContext,
    ) -> str:
        session_part = context.session_id or "default"
        return "::".join(
            [
                context.channel_id or "api",
                context.client_id or "default",
                session_part,
                agent_id,
                user_id,
            ]
        )
