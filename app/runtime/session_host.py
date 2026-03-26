"""Session host that separates client/session handling from persona orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..time_utils import utc_now
from ..types.schemas import (
    AgentProfile,
    EmbodiedInteraction,
    PersonaCard,
    TurnResponse,
    sanitize_display_name,
    sanitize_occupation,
)
from ..services.embodied_interaction_engine import EmbodiedInteractionEngine
from ..services.embodied_ritual_tracker import EmbodiedRitualTracker
from .channel_adapter import ChannelAdapter, ChannelContext
from .request_mapper import RequestMapper


@dataclass
class SessionContext:
    """Session-level state tracked outside the persona core."""

    session_key: str
    agent_id: str
    user_id: str
    channel: ChannelContext
    history: List[object] = field(default_factory=list)
    embodied_history: List[Dict[str, Any]] = field(default_factory=list)
    ritual_history: List[Dict[str, Any]] = field(default_factory=list)
    ritual_evidence: Dict[str, Any] = field(default_factory=dict)
    ritual_evidence_updated_at: Optional[object] = None
    emitted_ritual_event_keys: List[str] = field(default_factory=list)
    total_requests: int = 0
    created_at: object = field(default_factory=utc_now)
    last_request_at: Optional[object] = None


class SessionHost:
    """Thin runtime container around the persona orchestrator."""

    def __init__(
        self,
        orchestrator,
        request_mapper: RequestMapper | None = None,
        channel_adapter: ChannelAdapter | None = None,
        longitudinal_tracker=None,
    ):
        self.orchestrator = orchestrator
        self.request_mapper = request_mapper or RequestMapper()
        self.channel_adapter = channel_adapter or ChannelAdapter()
        self.embodied_interaction_engine = EmbodiedInteractionEngine()
        self.embodied_ritual_tracker = EmbodiedRitualTracker()
        self.longitudinal_tracker = longitudinal_tracker
        self._sessions: Dict[str, SessionContext] = {}
        self._call_log: List[Dict[str, Any]] = []

    def handle_chat(
        self,
        *,
        agent_id: str,
        user_id: str,
        message: str,
        history: Optional[List[object]] = None,
        debug: bool = False,
        channel_id: str = "api",
        session_id: Optional[str] = None,
        client_id: str = "default",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> TurnResponse:
        channel = self.channel_adapter.normalize(
            channel_id=channel_id,
            session_id=session_id,
            client_id=client_id,
            metadata=metadata,
        )
        session = self._get_or_create_session(agent_id, user_id, channel)
        self.ensure_agent(agent_id, user_id)

        normalized_history = self.request_mapper.normalize_history(history)
        if normalized_history:
            session.history = normalized_history

        timestamp = utc_now()
        dialogue_ritual = self.embodied_ritual_tracker.record_message(
            history=session.ritual_history,
            message=message,
            timestamp=timestamp,
        )
        if dialogue_ritual:
            dialogue_ritual = self._merge_with_recent_ritual(session, dialogue_ritual, timestamp)
            self._update_session_ritual(session, dialogue_ritual, timestamp)

        ritual_event_candidate = self._build_ritual_event_candidate(session)
        turn_metadata = self.build_request_metadata(
            channel=channel,
            session=session,
            metadata=channel.metadata,
            ritual_event_candidate=ritual_event_candidate,
        )

        turn_request = self.request_mapper.build_turn_request(
            agent_id=agent_id,
            user_id=user_id,
            message=message,
            history=session.history,
            debug=debug,
            metadata=turn_metadata,
        )
        internal_response = self.orchestrator.process_turn(turn_request, debug=True)

        session.history = self.request_mapper.extend_history(
            session.history,
            user_message=message,
            assistant_message=internal_response.response_text,
        )
        session.total_requests += 1
        session.last_request_at = timestamp

        profile = self.get_profile(agent_id)
        if profile and self.longitudinal_tracker:
            self.longitudinal_tracker.record_chat_turn(
                session=session,
                profile=profile,
                message=message,
                response=internal_response,
                debug=internal_response.debug,
            )

        self._call_log.append(
            {
                "session_key": session.session_key,
                "agent_id": agent_id,
                "user_id": user_id,
                "channel_id": channel.channel_id,
                "session_id": channel.session_id,
                "timestamp": session.last_request_at,
                "debug": debug,
            }
        )
        self._call_log = self._call_log[-100:]
        return TurnResponse(
            response_text=internal_response.response_text,
            agent_id=internal_response.agent_id,
            turn_id=internal_response.turn_id,
            debug=internal_response.debug if debug else None,
        )

    def ensure_agent(self, agent_id: str, user_id: str) -> AgentProfile:
        profile = self.orchestrator.agent_repo.get(agent_id)
        if profile:
            return profile
        return self.orchestrator.agent_repo.create(agent_id, user_id)

    def get_profile(self, agent_id: str) -> Optional[AgentProfile]:
        return self.orchestrator.agent_repo.get(agent_id)

    def update_profile(
        self,
        *,
        agent_id: str,
        user_id: str,
        display_name: Optional[str] = None,
        persona_card: Optional[Dict[str, Any]] = None,
    ) -> AgentProfile:
        profile = self.get_profile(agent_id) or self.ensure_agent(agent_id, user_id)

        if display_name is not None:
            normalized_name = sanitize_display_name(display_name)
            if normalized_name:
                profile.display_name = normalized_name

        if persona_card is not None:
            merged = profile.persona_card.model_dump(mode="json")
            merged.update({key: value for key, value in persona_card.items() if value is not None})
            if "occupation" in merged:
                merged["occupation"] = sanitize_occupation(merged.get("occupation", ""))
            profile.persona_card = PersonaCard(**merged)

        profile.persona_card.is_customized = True
        profile.meta.updated_at = utc_now()
        return self.orchestrator.agent_repo.update(profile)

    def handle_embodied_interaction(
        self,
        *,
        agent_id: str,
        user_id: str,
        interaction: EmbodiedInteraction,
        channel_id: str = "api",
        session_id: Optional[str] = None,
        client_id: str = "default",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        channel = self.channel_adapter.normalize(
            channel_id=channel_id,
            session_id=session_id,
            client_id=client_id,
            metadata=metadata,
        )
        session = self._get_or_create_session(agent_id, user_id, channel)
        profile = self.ensure_agent(agent_id, user_id)
        timestamp = utc_now()

        next_state, effects = self.embodied_interaction_engine.apply(
            current_state=profile.current_state,
            interaction=interaction,
        )
        session.embodied_history.append(
            {
                "interaction_type": interaction.interaction_type,
                "target": interaction.target,
                "intensity": interaction.intensity,
                "duration_ms": interaction.duration_ms,
                "timestamp": timestamp,
            }
        )
        ritual_evidence = self.embodied_ritual_tracker.record_embodied(
            history=session.ritual_history,
            interaction=interaction,
            timestamp=timestamp,
        )
        if ritual_evidence:
            self._update_session_ritual(session, ritual_evidence, timestamp)
            ritual_boost = 1 if ritual_evidence["strength"] < 0.8 else 2
            next_state.closeness = min(95, next_state.closeness + ritual_boost)
            next_state.play_mode = min(80, next_state.play_mode + 1)
            effects["ritual_boost"] = ritual_boost
            effects["ritual_strength"] = ritual_evidence["strength"]

        profile.current_state = next_state
        profile.meta.last_active_at = timestamp
        self.orchestrator.agent_repo.update(profile)

        if self.longitudinal_tracker:
            self.longitudinal_tracker.record_interaction_turn(
                session=session,
                profile=profile,
                interaction=interaction,
                result={
                    "agent_id": agent_id,
                    "current_state": profile.current_state.model_dump(),
                    "applied_effects": effects,
                    "ritual_evidence": ritual_evidence,
                },
            )

        session.total_requests += 1
        session.last_request_at = timestamp
        self._call_log.append(
            {
                "session_key": session.session_key,
                "agent_id": agent_id,
                "user_id": user_id,
                "channel_id": channel.channel_id,
                "session_id": channel.session_id,
                "timestamp": session.last_request_at,
                "interaction_type": interaction.interaction_type,
                "ritual_evidence": ritual_evidence,
            }
        )
        self._call_log = self._call_log[-100:]

        return {
            "agent_id": agent_id,
            "current_state": profile.current_state.model_dump(),
            "applied_effects": effects,
            "ritual_evidence": ritual_evidence,
        }

    def get_session(self, agent_id: str, user_id: str, channel_id: str = "api", session_id: Optional[str] = None, client_id: str = "default") -> Optional[SessionContext]:
        channel = self.channel_adapter.normalize(
            channel_id=channel_id,
            session_id=session_id,
            client_id=client_id,
        )
        session_key = self.channel_adapter.build_session_key(agent_id, user_id, channel)
        return self._sessions.get(session_key)

    def list_recent_calls(self) -> List[Dict[str, Any]]:
        return list(self._call_log)

    def reset_agent(self, agent_id: str):
        profile = self.orchestrator.reset_agent(agent_id)
        keys_to_remove = [key for key, session in self._sessions.items() if session.agent_id == agent_id]
        for key in keys_to_remove:
            self._sessions.pop(key, None)
        self._call_log = [entry for entry in self._call_log if entry["agent_id"] != agent_id]
        if self.longitudinal_tracker:
            self.longitudinal_tracker.clear_agent(agent_id)
        return profile

    def _get_or_create_session(self, agent_id: str, user_id: str, channel: ChannelContext) -> SessionContext:
        session_key = self.channel_adapter.build_session_key(agent_id, user_id, channel)
        session = self._sessions.get(session_key)
        if session is None:
            session = SessionContext(
                session_key=session_key,
                agent_id=agent_id,
                user_id=user_id,
                channel=channel,
            )
            self._sessions[session_key] = session
        return session

    def build_request_metadata(
        self,
        *,
        channel: ChannelContext,
        session: SessionContext,
        metadata: Optional[Dict[str, Any]] = None,
        ritual_event_candidate: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return {
            "channel_id": channel.channel_id,
            "session_id": channel.session_id,
            "client_id": channel.client_id,
            "session_key": session.session_key,
            "request_count": session.total_requests + 1,
            "ritual_evidence": session.ritual_evidence,
            "ritual_event_candidate": ritual_event_candidate or {},
            **(metadata or {}),
        }

    def _build_ritual_event_candidate(self, session: SessionContext) -> Dict[str, Any]:
        ritual = session.ritual_evidence
        if not ritual:
            return {}

        ritual_key = ritual.get("ritual_key")
        if not ritual_key or ritual_key in session.emitted_ritual_event_keys:
            return {}

        strength = float(ritual.get("strength", 0.0))
        count = int(ritual.get("count", 0))
        min_count = 2 if ritual.get("ritual_type") in {"dialogue", "timing", "repair"} else 3
        if strength < 0.72 or count < min_count:
            return {}

        session.emitted_ritual_event_keys.append(ritual_key)
        session.emitted_ritual_event_keys = session.emitted_ritual_event_keys[-10:]
        return dict(ritual)

    def _update_session_ritual(self, session: SessionContext, evidence: Dict[str, Any], timestamp) -> None:
        current = session.ritual_evidence or {}
        if not current:
            session.ritual_evidence = dict(evidence)
            session.ritual_evidence_updated_at = timestamp
            return

        current_strength = float(current.get("strength", 0.0))
        next_strength = float(evidence.get("strength", 0.0))
        current_count = int(current.get("count", 0))
        next_count = int(evidence.get("count", 0))

        if next_strength > current_strength or (
            abs(next_strength - current_strength) < 0.05 and next_count >= current_count
        ):
            session.ritual_evidence = dict(evidence)
            session.ritual_evidence_updated_at = timestamp

    def _merge_with_recent_ritual(
        self,
        session: SessionContext,
        dialogue_evidence: Dict[str, Any],
        timestamp,
    ) -> Dict[str, Any]:
        current = session.ritual_evidence or {}
        updated_at = session.ritual_evidence_updated_at
        if not current or not updated_at:
            return dialogue_evidence

        if current.get("source") != "embodied":
            return dialogue_evidence

        if (timestamp - updated_at).total_seconds() > 120:
            return dialogue_evidence

        current_type = current.get("ritual_type")
        if current_type != "touch":
            return dialogue_evidence

        merged_strength = round(
            min(
                1.0,
                float(current.get("strength", 0.0)) * 0.48
                + float(dialogue_evidence.get("strength", 0.0)) * 0.44
                + 0.1,
            ),
            3,
        )
        return {
            "ritual_key": f"mixed:{current.get('ritual_key')}+{dialogue_evidence.get('ritual_key')}",
            "label": f"{current.get('label', 'touch_ritual')}__{dialogue_evidence.get('label', 'dialogue_ritual')}",
            "ritual_type": "mixed",
            "source": "mixed",
            "count": max(int(current.get("count", 0)), int(dialogue_evidence.get("count", 0))),
            "average_interval_ms": int(
                (
                    int(current.get("average_interval_ms", 0))
                    + int(dialogue_evidence.get("average_interval_ms", 0))
                )
                / 2
            ),
            "strength": merged_strength,
            "interaction_type": "mixed",
            "target": f"{current.get('target', 'touch')}+dialogue",
            "components": [
                current.get("ritual_key"),
                dialogue_evidence.get("ritual_key"),
            ],
            "detected_at": timestamp.isoformat(),
        }
