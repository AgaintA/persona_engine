"""Preference engine for stable soft inclinations."""

from __future__ import annotations

from ..types.enums import EventType
from ..types.schemas import (
    CurrentState,
    EventItem,
    InteractionSignal,
    PreferenceProfile,
    RelationshipSnapshot,
)


class PreferenceEngine:
    """Update stable soft preferences from repeated interaction style."""

    def update(
        self,
        current_preferences: PreferenceProfile,
        signal: InteractionSignal,
        events: list[EventItem],
        relationship: RelationshipSnapshot,
        current_state: CurrentState,
    ) -> PreferenceProfile:
        next_preferences = current_preferences.model_copy(deep=True)
        shaping = signal.shaping_signals

        self._adjust(next_preferences, "honest_difference", -1)
        self._adjust(next_preferences, "gentle_repair", -1)
        self._adjust(next_preferences, "shared_ritual", -1)
        self._adjust(next_preferences, "playful_lightness", -1)
        self._adjust(next_preferences, "reflective_depth", -1)
        self._adjust(next_preferences, "autonomous_presence", -1)

        if shaping.acceptance_of_difference > 0.45:
            self._adjust(next_preferences, "honest_difference", 6)
            self._adjust(next_preferences, "autonomous_presence", 4)

        if shaping.repair_attempt > 0.4 or shaping.boundary_respect > 0.45:
            self._adjust(next_preferences, "gentle_repair", 5)

        if shaping.humor_invitation > 0.45:
            self._adjust(next_preferences, "playful_lightness", 6)

        if shaping.emotional_disclosure > 0.4 or "relationship" in signal.semantic_topic or "disclosure" in signal.semantic_topic:
            self._adjust(next_preferences, "reflective_depth", 5)

        if shaping.co_creation_intent > 0.45:
            self._adjust(next_preferences, "shared_ritual", 3)
            self._adjust(next_preferences, "autonomous_presence", 2)
            self._adjust(next_preferences, "reflective_depth", 2)

        if shaping.control_pressure > 0.45:
            self._adjust(next_preferences, "autonomous_presence", 7)
            self._adjust(next_preferences, "honest_difference", 3)
            self._adjust(next_preferences, "playful_lightness", -3)

        if relationship.ritual_density > 22 or relationship.shared_worldness > 30:
            self._adjust(next_preferences, "shared_ritual", 3)

        if current_state.warm_residue > 60:
            self._adjust(next_preferences, "gentle_repair", 2)
            self._adjust(next_preferences, "reflective_depth", 2)

        if current_state.guarded_residue > 55:
            self._adjust(next_preferences, "autonomous_presence", 3)

        for event in events:
            if event.event_type == EventType.RITUAL_FORMATION:
                self._adjust(next_preferences, "shared_ritual", 8)
            elif event.event_type == EventType.REPAIR:
                self._adjust(next_preferences, "gentle_repair", 8)
            elif event.event_type == EventType.CO_CREATION_MILESTONE:
                self._adjust(next_preferences, "reflective_depth", 4)
                self._adjust(next_preferences, "autonomous_presence", 3)
            elif event.event_type == EventType.AFFIRMATION_OF_IDENTITY:
                self._adjust(next_preferences, "honest_difference", 4)
                self._adjust(next_preferences, "autonomous_presence", 3)

        return next_preferences

    @staticmethod
    def _adjust(preferences: PreferenceProfile, field: str, delta: int) -> None:
        current = int(getattr(preferences, field))
        setattr(preferences, field, max(0, min(100, current + delta)))
