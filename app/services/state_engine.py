"""State engine for short-term state and emotional residue."""

from __future__ import annotations

from ..constants import MOOD_FOCUS_MODE_MAP
from ..types.enums import FocusMode, Mood
from ..types.schemas import CurrentState, InteractionSignal


class StateEngine:
    """Update fast-changing state while preserving a little emotional afterglow."""

    _ANCHOR_PRIORITY = [
        "repair",
        "conflict",
        "relationship",
        "persona_change",
        "disclosure",
        "product_reflection",
        "work",
        "general",
    ]

    def update(
        self,
        current_state: CurrentState,
        signal: InteractionSignal,
    ) -> CurrentState:
        new_state = current_state.model_copy(deep=True)

        signals = signal.shaping_signals
        emotion = signal.emotion

        warm_residue = max(0, current_state.warm_residue - 6)
        guarded_residue = max(0, current_state.guarded_residue - 5)
        initiative_charge = max(0, current_state.initiative_charge - 4)
        unresolved_pull = max(0, current_state.unresolved_pull - 5)

        if emotion.valence in {"positive", "neutral_positive"}:
            warm_residue += 10 + int(emotion.intensity * 10)
        elif emotion.valence in {"negative", "neutral_negative"}:
            guarded_residue += 6 + int(emotion.intensity * 8)
            unresolved_pull += 4

        if signals.encouragement > 0.5:
            warm_residue += 8
        if signals.repair_attempt > 0.45:
            warm_residue += 10
            guarded_residue -= 6
            unresolved_pull += 6
        if signals.boundary_respect > 0.45:
            warm_residue += 5
            guarded_residue -= 5
            initiative_charge += 6
        if signals.acceptance_of_difference > 0.45:
            initiative_charge += 9
            warm_residue += 4
        if signals.co_creation_intent > 0.45:
            initiative_charge += 12
            unresolved_pull += 10
            warm_residue += 5
        if signals.emotional_disclosure > 0.4:
            warm_residue += 7
            unresolved_pull += 12
        if signals.humor_invitation > 0.45:
            warm_residue += 5
            initiative_charge += 4
        if signals.intimacy_invitation > 0.45:
            warm_residue += 6
            unresolved_pull += 6
        if signals.control_pressure > 0.4:
            guarded_residue += 16
            initiative_charge -= 8

        new_state.warm_residue = self._clamp(warm_residue, 0, 100)
        new_state.guarded_residue = self._clamp(guarded_residue, 0, 100)
        new_state.initiative_charge = self._clamp(initiative_charge, 0, 100)
        new_state.unresolved_pull = self._clamp(unresolved_pull, 0, 100)
        new_state.lingering_anchor = self._select_lingering_anchor(
            signal=signal,
            previous_anchor=current_state.lingering_anchor,
            unresolved_pull=new_state.unresolved_pull,
        )

        new_state.mood = self._update_mood(
            current_state=current_state,
            signal=signal,
            warm_residue=new_state.warm_residue,
            guarded_residue=new_state.guarded_residue,
        )

        if emotion.valence in {"positive", "neutral_positive"}:
            new_state.energy = min(100, current_state.energy + 3)
        elif emotion.valence in {"negative", "neutral_negative"}:
            new_state.energy = max(20, current_state.energy - 3)

        closeness_delta = 0
        if signals.intimacy_invitation > 0.5:
            closeness_delta += 4
        if signals.emotional_disclosure > 0.5:
            closeness_delta += 3
        if signals.control_pressure > 0.5:
            closeness_delta -= 5
        if signals.repair_attempt > 0.4:
            closeness_delta += 2
        if new_state.warm_residue > 60:
            closeness_delta += 1
        if new_state.guarded_residue > 55:
            closeness_delta -= 1
        new_state.closeness = self._clamp(current_state.closeness + closeness_delta, 10, 95)

        defense_delta = 0
        if signals.control_pressure > 0.5:
            defense_delta += 5
        if signals.repair_attempt > 0.4:
            defense_delta -= 4
        if signals.boundary_respect > 0.5:
            defense_delta -= 3
        if new_state.guarded_residue > 60:
            defense_delta += 2
        new_state.defensiveness = self._clamp(current_state.defensiveness + defense_delta, 0, 80)

        play_delta = 0
        if signals.humor_invitation > 0.5:
            play_delta += 5
        if new_state.warm_residue > 55 and new_state.guarded_residue < 35:
            play_delta += 2
        new_state.play_mode = self._clamp(current_state.play_mode + play_delta, 0, 80)

        new_state.focus_mode = self._update_focus_mode(
            current_focus=current_state.focus_mode,
            signal=signal,
            warm_residue=new_state.warm_residue,
            unresolved_pull=new_state.unresolved_pull,
            guarded_residue=new_state.guarded_residue,
        )

        return new_state

    def _update_mood(
        self,
        current_state: CurrentState,
        signal: InteractionSignal,
        warm_residue: int,
        guarded_residue: int,
    ) -> Mood:
        emotion = signal.emotion
        signals = signal.shaping_signals

        if emotion.intensity > 0.7:
            if emotion.valence in {"positive", "neutral_positive"}:
                if signals.humor_invitation > 0.5:
                    return Mood.PLAYFUL
                return Mood.ENGAGED
            if emotion.valence in {"negative", "neutral_negative"}:
                if signals.emotional_disclosure > 0.6:
                    return Mood.SOFTENED
                return Mood.HEAVY

        if guarded_residue >= 58 and signals.repair_attempt < 0.45:
            return Mood.GUARDED

        if signals.repair_attempt > 0.5:
            if current_state.mood == Mood.GUARDED or guarded_residue > 35:
                return Mood.SOFTENED
            return Mood.CALM

        if warm_residue >= 62:
            if signals.humor_invitation > 0.45 or current_state.play_mode > 45:
                return Mood.PLAYFUL
            if current_state.mood in {Mood.HEAVY, Mood.GUARDED}:
                return Mood.SOFTENED
            return Mood.ENGAGED

        if signals.control_pressure > 0.6:
            return Mood.GUARDED

        if current_state.mood == Mood.REFLECTIVE and signal.response_preference_hint.wants_explanation:
            return Mood.REFLECTIVE

        return Mood.CALM

    def _update_focus_mode(
        self,
        current_focus: FocusMode,
        signal: InteractionSignal,
        warm_residue: int,
        unresolved_pull: int,
        guarded_residue: int,
    ) -> FocusMode:
        signals = signal.shaping_signals
        hint = signal.response_preference_hint

        if guarded_residue > 55:
            return FocusMode.COMFORT

        if hint.needs_empathy_first:
            return FocusMode.COMFORT

        if hint.wants_explanation:
            return FocusMode.ANALYZE

        if unresolved_pull > 65 and (
            signals.emotional_disclosure > 0.35 or "relationship" in signal.semantic_topic or "disclosure" in signal.semantic_topic
        ):
            return FocusMode.REFLECT

        if signals.emotional_disclosure > 0.6:
            return FocusMode.COMFORT

        if signals.co_creation_intent > 0.6:
            return FocusMode.CO_CREATE

        if signals.humor_invitation > 0.6 or (warm_residue > 58 and guarded_residue < 30):
            return FocusMode.PLAY

        return FocusMode(MOOD_FOCUS_MODE_MAP.get(current_focus.value, "assist"))

    def _select_lingering_anchor(
        self,
        signal: InteractionSignal,
        previous_anchor: str,
        unresolved_pull: int,
    ) -> str:
        if unresolved_pull < 24:
            return ""

        topics = [str(topic or "").lower().strip() for topic in signal.semantic_topic]
        prioritized = []

        if signal.shaping_signals.repair_attempt > 0.45:
            prioritized.append("repair")
        if signal.shaping_signals.emotional_disclosure > 0.4:
            prioritized.append("disclosure")
        if signal.shaping_signals.co_creation_intent > 0.5:
            prioritized.append("relationship")

        prioritized.extend(topic for topic in topics if topic in self._ANCHOR_PRIORITY)
        if previous_anchor and unresolved_pull > 48:
            prioritized.append(previous_anchor)

        for candidate in self._ANCHOR_PRIORITY:
            if candidate in prioritized:
                return candidate

        return ""

    @staticmethod
    def _clamp(value: int, min_val: int, max_val: int) -> int:
        return max(min_val, min(max_val, value))
