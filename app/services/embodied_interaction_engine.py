"""Apply embodied frontend interactions to short-term state only."""

from __future__ import annotations

from typing import Dict, Tuple

from ..types.enums import FocusMode, Mood
from ..types.schemas import CurrentState, EmbodiedInteraction


class EmbodiedInteractionEngine:
    """Translate avatar interactions into temporary state shifts."""

    def apply(
        self,
        current_state: CurrentState,
        interaction: EmbodiedInteraction,
    ) -> Tuple[CurrentState, Dict[str, int | str]]:
        next_state = current_state.model_copy(deep=True)
        interaction_type = interaction.interaction_type.lower()
        target = interaction.target.lower()
        intensity = max(0.0, min(1.0, interaction.intensity))
        duration_ms = max(0, interaction.duration_ms)

        effects: Dict[str, int | str] = {
            "interaction_type": interaction_type,
            "target": target,
            "duration_ms": duration_ms,
        }

        if interaction_type == "tap":
            closeness_delta = 1 + round(intensity * 2)
            play_delta = 1 + round(intensity * 3)
            energy_delta = 1

            if target == "head":
                closeness_delta += 1
            if next_state.defensiveness >= 40:
                closeness_delta = max(0, closeness_delta - 1)

            next_state.closeness = self._clamp(next_state.closeness + closeness_delta, 10, 95)
            next_state.play_mode = self._clamp(next_state.play_mode + play_delta, 0, 80)
            next_state.energy = self._clamp(next_state.energy + energy_delta, 20, 100)
            next_state.defensiveness = self._clamp(next_state.defensiveness - 1, 0, 80)
            next_state.mood = Mood.PLAYFUL if next_state.play_mode >= 30 else Mood.ENGAGED
            next_state.focus_mode = FocusMode.PLAY

            effects.update(
                {
                    "closeness_delta": closeness_delta,
                    "play_mode_delta": play_delta,
                    "energy_delta": energy_delta,
                    "defensiveness_delta": -1,
                    "mood": next_state.mood.value,
                }
            )
            return next_state, effects

        if interaction_type == "drag":
            rough_drag = intensity >= 0.65 or duration_ms >= 1400
            if rough_drag:
                defense_delta = 3 + round(intensity * 4)
                closeness_delta = -(1 + round(intensity * 2))
                next_state.defensiveness = self._clamp(next_state.defensiveness + defense_delta, 0, 80)
                next_state.closeness = self._clamp(next_state.closeness + closeness_delta, 10, 95)
                next_state.energy = self._clamp(next_state.energy - 1, 20, 100)
                next_state.mood = Mood.GUARDED
                next_state.focus_mode = FocusMode.ASSIST
                effects.update(
                    {
                        "defensiveness_delta": defense_delta,
                        "closeness_delta": closeness_delta,
                        "energy_delta": -1,
                        "mood": next_state.mood.value,
                    }
                )
                return next_state, effects

            closeness_delta = 1
            play_delta = 2
            next_state.closeness = self._clamp(next_state.closeness + closeness_delta, 10, 95)
            next_state.play_mode = self._clamp(next_state.play_mode + play_delta, 0, 80)
            next_state.mood = Mood.ENGAGED
            next_state.focus_mode = FocusMode.PLAY
            effects.update(
                {
                    "closeness_delta": closeness_delta,
                    "play_mode_delta": play_delta,
                    "mood": next_state.mood.value,
                }
            )
            return next_state, effects

        effects["mood"] = next_state.mood.value
        return next_state, effects

    def _clamp(self, value: int, min_value: int, max_value: int) -> int:
        return max(min_value, min(max_value, value))
