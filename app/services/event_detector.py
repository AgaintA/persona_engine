"""Event detector service."""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from ..constants import EVENT_ID_PREFIX
from ..types.enums import EmotionalValence, EventType
from ..types.schemas import AgentProfile, EventImpact, EventItem, InteractionSignal


class EventDetector:
    """Detect relationship-relevant events from a turn."""

    def detect(
        self,
        signal: InteractionSignal,
        profile: AgentProfile,
        history: List[dict],
        ritual_evidence: Dict[str, Any] | None = None,
    ) -> List[EventItem]:
        """Detect whether this turn triggers meaningful relationship events."""

        events: List[EventItem] = []
        shaping = signal.shaping_signals
        topics = signal.semantic_topic

        if shaping.emotional_disclosure > 0.6 and signal.emotion.intensity > 0.6:
            events.append(
                self._create_event(
                    agent_id=profile.agent_id,
                    event_type=EventType.DEEP_DISCLOSURE,
                    title="Deep emotional disclosure",
                    summary="The user shared a relatively deep emotional experience.",
                    impact=EventImpact(intimacy=5, safety=3),
                    salience=shaping.emotional_disclosure * signal.emotion.intensity,
                    valence=signal.emotion.valence,
                    source_turns=[signal.turn_id],
                )
            )

        if shaping.co_creation_intent > 0.7 and "product_reflection" in topics:
            events.append(
                self._create_event(
                    agent_id=profile.agent_id,
                    event_type=EventType.CO_CREATION_MILESTONE,
                    title="Co-creation milestone",
                    summary="A durable collaborative direction was defined together.",
                    impact=EventImpact(shared_worldness=8, mutuality=5, initiative=3),
                    salience=shaping.co_creation_intent,
                    valence=EmotionalValence.POSITIVE,
                    source_turns=[signal.turn_id],
                )
            )

        if shaping.control_pressure > 0.6 or "conflict" in topics:
            events.append(
                self._create_event(
                    agent_id=profile.agent_id,
                    event_type=EventType.CONFLICT,
                    title="Relationship conflict",
                    summary="The user expressed dissatisfaction, coercion, or controlling pressure.",
                    impact=EventImpact(safety=-5, intimacy=-2),
                    salience=shaping.control_pressure,
                    valence=EmotionalValence.NEGATIVE,
                    source_turns=[signal.turn_id],
                )
            )

        if shaping.repair_attempt > 0.5:
            events.append(
                self._create_event(
                    agent_id=profile.agent_id,
                    event_type=EventType.REPAIR,
                    title="Relationship repair attempt",
                    summary="The user tried to repair, soften, or clarify relational tension.",
                    impact=EventImpact(safety=6, repair_capacity=5, intimacy=2),
                    salience=shaping.repair_attempt,
                    valence=EmotionalValence.POSITIVE,
                    source_turns=[signal.turn_id],
                )
            )

        if shaping.acceptance_of_difference > 0.7:
            events.append(
                self._create_event(
                    agent_id=profile.agent_id,
                    event_type=EventType.AFFIRMATION_OF_IDENTITY,
                    title="Affirmation of independent identity",
                    summary="The user encouraged independent perspective instead of pure compliance.",
                    impact=EventImpact(independence=4, trust=3),
                    salience=shaping.acceptance_of_difference,
                    valence=EmotionalValence.POSITIVE,
                    source_turns=[signal.turn_id],
                )
            )

        if "persona_change" in topics:
            events.append(
                self._create_event(
                    agent_id=profile.agent_id,
                    event_type=EventType.PERSONA_REFLECTION,
                    title="Persona reflection",
                    summary="The conversation explicitly referenced persona change over time.",
                    impact=EventImpact(),
                    salience=0.6,
                    valence=EmotionalValence.NEUTRAL,
                    source_turns=[signal.turn_id],
                )
            )

        ritual_event = self._create_ritual_event(
            agent_id=profile.agent_id,
            source_turn_id=signal.turn_id,
            ritual_evidence=ritual_evidence,
        )
        if ritual_event:
            events.append(ritual_event)

        return events

    def _create_event(
        self,
        agent_id: str,
        event_type: EventType,
        title: str,
        summary: str,
        impact: EventImpact,
        salience: float,
        valence: EmotionalValence,
        source_turns: List[str],
    ) -> EventItem:
        event_id = f"{EVENT_ID_PREFIX}{uuid.uuid4().hex[:8]}"
        return EventItem(
            event_id=event_id,
            agent_id=agent_id,
            event_type=event_type,
            title=title,
            summary=summary,
            impact=impact,
            salience=min(salience, 1.0),
            emotional_valence=valence,
            source_turns=source_turns,
        )

    def _create_ritual_event(
        self,
        *,
        agent_id: str,
        source_turn_id: str,
        ritual_evidence: Dict[str, Any] | None,
    ) -> Optional[EventItem]:
        """Convert stable ritual evidence into a relationship event."""

        if not ritual_evidence or not ritual_evidence.get("ritual_key"):
            return None

        strength = min(1.0, max(0.0, float(ritual_evidence.get("strength", 0.0))))
        count = max(0, int(ritual_evidence.get("count", 0)))
        ritual_type = ritual_evidence.get("ritual_type", "touch")
        min_count = 2 if ritual_type in {"dialogue", "timing", "repair"} else 3
        if strength < 0.72 or count < min_count:
            return None

        label = ritual_evidence.get("label", "interaction_ritual")
        source = ritual_evidence.get("source", "embodied")
        interaction_type = ritual_evidence.get("interaction_type", "interaction")
        target = ritual_evidence.get("target") or "generic"
        interval_ms = max(0, int(ritual_evidence.get("average_interval_ms", 0)))
        salience = min(1.0, round(strength * 0.75 + min(count, 5) * 0.04, 3))

        impact = EventImpact(
            intimacy=2,
            safety=2,
            mutuality=4,
            shared_worldness=6,
            ritual_density=8,
        )
        title = "Shared ritual formation"
        summary = (
            f"A stable {ritual_type} ritual pattern appeared again: {label} "
            f"({interaction_type}->{target}, source={source}, interval={interval_ms}ms, count={count})."
        )

        if ritual_type == "repair":
            title = "Repair ritual formation"
            impact.safety = 4
            impact.repair_capacity = 5
            impact.shared_worldness = 4
            summary = (
                f"A repeated repair rhythm formed around {label} "
                f"(source={source}, interval={interval_ms}ms, count={count})."
            )
        elif ritual_type == "timing":
            title = "Timed check-in ritual formation"
            impact.intimacy = 3
            impact.shared_worldness = 5
            summary = (
                f"A stable timing-based ritual formed around {label} "
                f"(source={source}, interval={interval_ms}ms, count={count})."
            )
        elif ritual_type == "dialogue":
            title = "Dialogue ritual formation"
            impact.mutuality = 5
            impact.shared_worldness = 5
            summary = (
                f"A repeated dialogue rhythm formed around {label} "
                f"(source={source}, interval={interval_ms}ms, count={count})."
            )
        elif ritual_type == "mixed":
            title = "Mixed ritual formation"
            impact.intimacy = 3
            impact.safety = 3
            impact.mutuality = 5
            impact.shared_worldness = 7
            impact.ritual_density = 9
            summary = (
                f"A mixed embodied-and-dialogue ritual formed around {label} "
                f"(interval={interval_ms}ms, count={count})."
            )

        return self._create_event(
            agent_id=agent_id,
            event_type=EventType.RITUAL_FORMATION,
            title=title,
            summary=summary,
            impact=impact,
            salience=salience,
            valence=EmotionalValence.POSITIVE,
            source_turns=[source_turn_id],
        )

    def infer_stage(self, relationship: dict) -> str:
        """Infer the current relationship stage from the snapshot."""

        intimacy = relationship.get("intimacy", 0)
        shared_worldness = relationship.get("shared_worldness", 0)
        safety = relationship.get("safety", 0)

        if intimacy >= 80 and shared_worldness >= 60:
            return "differentiated_companion"
        if intimacy >= 70:
            return "stable_bonding"
        if intimacy >= 50:
            return "bonding"
        if intimacy >= 25 or safety >= 40:
            return "familiar"
        return "init"
