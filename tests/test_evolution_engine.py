"""Tests for evolution_engine module"""

import pytest
from app.services.evolution_engine import EvolutionEngine
from app.types.schemas import (
    TraitSnapshot, RelationshipSnapshot, InteractionSignal,
    ShapingSignals, Emotion, ResponsePreferenceHint
)
from app.types.enums import RelationshipStage, Mood, FocusMode, EmotionalValence


class TestEvolutionEngine:
    def test_update_traits_basic(self):
        """Test basic trait update"""
        engine = EvolutionEngine()

        current_traits = TraitSnapshot(
            warmth=70, initiative=55, humor=35, trust=60,
            independence=58, boundary=52, stability=68,
            expressiveness=60, reflectiveness=58, depth_preference=65
        )

        signal = InteractionSignal(
            turn_id="t1",
            agent_id="agent_001",
            user_input="test",
            semantic_topic=[],
            emotion=Emotion(primary="neutral", intensity=0.5, valence=EmotionalValence.NEUTRAL),
            shaping_signals=ShapingSignals(encouragement=0.5),
            event_candidates=[],
            response_preference_hint=ResponsePreferenceHint(),
        )

        new_traits, delta = engine.update_traits(
            current_traits=current_traits,
            signal=signal,
            events=[],
            long_term_signals={},
            recent_trend={},
        )

        assert new_traits is not None
        assert delta is not None

    def test_update_traits_bounds(self):
        """Test trait values stay within bounds"""
        engine = EvolutionEngine()

        # Start with extreme values
        current_traits = TraitSnapshot(
            warmth=95, initiative=95, humor=95, trust=95,
            independence=95, boundary=95, stability=95,
            expressiveness=95, reflectiveness=95, depth_preference=95
        )

        signal = InteractionSignal(
            turn_id="t1",
            agent_id="agent_001",
            user_input="test",
            semantic_topic=[],
            emotion=Emotion(primary="happy", intensity=0.9, valence=EmotionalValence.POSITIVE),
            shaping_signals=ShapingSignals(encouragement=1.0),
            event_candidates=[],
            response_preference_hint=ResponsePreferenceHint(),
        )

        new_traits, _ = engine.update_traits(
            current_traits=current_traits,
            signal=signal,
            events=[],
            long_term_signals={"encouragement": 1.0},
            recent_trend={},
        )

        # Values should not exceed 100
        for trait_name in new_traits.model_dump():
            assert getattr(new_traits, trait_name) <= 100

    def test_update_relationship(self):
        """Test relationship update"""
        engine = EvolutionEngine()

        current_rel = RelationshipSnapshot(
            stage=RelationshipStage.FAMILIAR,
            intimacy=30, safety=40, repair_capacity=30,
            mutuality=35, shared_worldness=15,
            ritual_density=5, volatility=20
        )

        signal = InteractionSignal(
            turn_id="t1",
            agent_id="agent_001",
            user_input="test",
            semantic_topic=[],
            emotion=Emotion(primary="neutral", intensity=0.5, valence=EmotionalValence.NEUTRAL),
            shaping_signals=ShapingSignals(intimacy_invitation=0.5),
            event_candidates=[],
            response_preference_hint=ResponsePreferenceHint(),
        )

        new_rel, delta = engine.update_relationship(
            current_relationship=current_rel,
            signal=signal,
            events=[],
        )

        assert new_rel is not None
        assert new_rel.intimacy >= 30  # Should increase with intimacy invitation

    def test_infer_stage(self):
        """Test relationship stage inference"""
        engine = EvolutionEngine()

        # Low intimacy -> init
        stage = engine._infer_stage({"intimacy": 10, "shared_worldness": 10, "safety": 20})
        assert stage == RelationshipStage.INIT

        # Medium intimacy -> familiar
        stage = engine._infer_stage({"intimacy": 35, "shared_worldness": 20, "safety": 45})
        assert stage == RelationshipStage.FAMILIAR
