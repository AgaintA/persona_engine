"""Tests for embodied interaction state updates."""

from app.services.embodied_interaction_engine import EmbodiedInteractionEngine
from app.types.enums import Mood
from app.types.schemas import CurrentState, EmbodiedInteraction


class TestEmbodiedInteractionEngine:
    def test_tap_increases_playfulness_and_closeness(self):
        engine = EmbodiedInteractionEngine()
        state = CurrentState(closeness=40, play_mode=20, defensiveness=10, energy=55)

        next_state, effects = engine.apply(
            state,
            EmbodiedInteraction(
                interaction_type="tap",
                target="head",
                intensity=0.8,
                duration_ms=120,
            ),
        )

        assert next_state.closeness > state.closeness
        assert next_state.play_mode > state.play_mode
        assert next_state.mood in {Mood.PLAYFUL, Mood.ENGAGED}
        assert effects["interaction_type"] == "tap"

    def test_rough_drag_increases_defensiveness(self):
        engine = EmbodiedInteractionEngine()
        state = CurrentState(closeness=50, play_mode=25, defensiveness=12, energy=60)

        next_state, effects = engine.apply(
            state,
            EmbodiedInteraction(
                interaction_type="drag",
                target="body",
                intensity=0.9,
                duration_ms=1800,
            ),
        )

        assert next_state.defensiveness > state.defensiveness
        assert next_state.closeness < state.closeness
        assert next_state.mood == Mood.GUARDED
        assert effects["interaction_type"] == "drag"
