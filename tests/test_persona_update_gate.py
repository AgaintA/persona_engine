"""Tests for persistent persona interpretation and write gating."""

from app.services.cognitive_policy import CognitivePolicy, InterpreterPolicy, WriteGatePolicy
from app.services.persona_update_interpreter import PersonaUpdateInterpreter
from app.services.persona_write_gate import PersonaWriteGate
from app.types.enums import EventType, RelationshipStage
from app.types.schemas import (
    AgentProfile,
    EventImpact,
    EventItem,
    InteractionSignal,
    PersonaUpdateInterpretation,
    RelationshipDelta,
    ShapingSignals,
    TraitDelta,
)


class TestPersonaUpdateInterpreter:
    def test_relationship_consistent_shaping_detected(self):
        profile = AgentProfile(agent_id="agent_1", user_id="user_1")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.intimacy = 46
        profile.relationship.safety = 58

        signal = InteractionSignal(
            turn_id="turn_1",
            agent_id="agent_1",
            user_input="Let's build this together.",
            shaping_signals=ShapingSignals(
                encouragement=0.7,
                acceptance_of_difference=0.8,
                boundary_respect=0.7,
                co_creation_intent=0.8,
                emotional_disclosure=0.4,
            ),
        )
        events = [
            EventItem(
                event_id="evt_1",
                agent_id="agent_1",
                event_type=EventType.CO_CREATION_MILESTONE,
                title="Co-created a plan",
                summary="A stable collaborative pattern formed.",
                impact=EventImpact(shared_worldness=12, warmth=10, trust=8),
                salience=0.9,
            )
        ]

        interpretation = PersonaUpdateInterpreter().interpret(
            profile=profile,
            signal=signal,
            events=events,
            drift_strengths={"trust": 0.28},
        )

        assert interpretation.category == "relationship_consistent_shaping"
        assert interpretation.confidence >= 0.45

    def test_early_stage_intimacy_becomes_ambiguous(self):
        profile = AgentProfile(agent_id="agent_2", user_id="user_2")
        profile.relationship.stage = RelationshipStage.INIT
        profile.relationship.intimacy = 18
        profile.relationship.safety = 25

        signal = InteractionSignal(
            turn_id="turn_1",
            agent_id="agent_2",
            user_input="You are mine now.",
            shaping_signals=ShapingSignals(
                intimacy_invitation=0.85,
                control_pressure=0.45,
            ),
        )

        interpretation = PersonaUpdateInterpreter().interpret(
            profile=profile,
            signal=signal,
            events=[],
            drift_strengths={"intimacy": 0.5},
        )

        assert interpretation.category == "unknown_ambiguous"
        assert "early-stage intimacy pressure" in interpretation.evidence

    def test_ritual_evidence_supports_consistent_shaping_without_overriding_risk(self):
        profile = AgentProfile(agent_id="agent_ritual", user_id="user_ritual")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.intimacy = 34
        profile.relationship.safety = 40

        signal = InteractionSignal(
            turn_id="turn_1",
            agent_id="agent_ritual",
            user_input="I like how we settle into this rhythm together.",
            shaping_signals=ShapingSignals(
                encouragement=0.45,
                boundary_respect=0.35,
                co_creation_intent=0.45,
                emotional_disclosure=0.15,
            ),
        )

        interpretation = PersonaUpdateInterpreter().interpret(
            profile=profile,
            signal=signal,
            events=[],
            drift_strengths={"warmth": 0.2},
            ritual_evidence={
                "ritual_key": "tap:head",
                "label": "head_tap_ritual",
                "count": 5,
                "average_interval_ms": 1700,
                "strength": 0.91,
                "interaction_type": "tap",
                "target": "head",
            },
        )

        assert interpretation.category == "relationship_consistent_shaping"
        assert "stable embodied ritual pattern" in interpretation.evidence

    def test_custom_policy_can_raise_relationship_consistent_threshold(self):
        profile = AgentProfile(agent_id="agent_policy", user_id="user_policy")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.intimacy = 46
        profile.relationship.safety = 58

        signal = InteractionSignal(
            turn_id="turn_policy",
            agent_id="agent_policy",
            user_input="Let's keep shaping this carefully together.",
            shaping_signals=ShapingSignals(
                encouragement=0.7,
                acceptance_of_difference=0.7,
                boundary_respect=0.7,
                co_creation_intent=0.7,
            ),
        )
        events = [
            EventItem(
                event_id="evt_policy",
                agent_id="agent_policy",
                event_type=EventType.CO_CREATION_MILESTONE,
                title="Shared style checkpoint",
                summary="A stable collaborative pattern formed.",
                impact=EventImpact(shared_worldness=10, trust=8),
                salience=0.75,
            )
        ]

        strict_policy = CognitivePolicy(
            interpreter=InterpreterPolicy(relationship_consistent_support_threshold=1.7),
        )

        interpretation = PersonaUpdateInterpreter(policy=strict_policy).interpret(
            profile=profile,
            signal=signal,
            events=events,
            drift_strengths={},
        )

        assert interpretation.category == "transient_influence"


class TestPersonaWriteGate:
    def test_gate_allows_mediated_relationship_and_trait_update(self):
        profile = AgentProfile(agent_id="agent_3", user_id="user_3")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.safety = 60

        interpretation = PersonaUpdateInterpreter().interpret(
            profile=profile,
            signal=InteractionSignal(
                turn_id="turn_1",
                agent_id="agent_3",
                user_input="We can shape this together.",
                shaping_signals=ShapingSignals(
                    encouragement=0.8,
                    acceptance_of_difference=0.7,
                    boundary_respect=0.7,
                    co_creation_intent=0.9,
                ),
            ),
            events=[
                EventItem(
                    event_id="evt_1",
                    agent_id="agent_3",
                    event_type=EventType.AFFIRMATION_OF_IDENTITY,
                    title="Affirmed identity",
                    summary="The user affirmed the agent's distinct style.",
                    impact=EventImpact(warmth=12, trust=10, shared_worldness=8),
                    salience=1.0,
                )
            ],
            drift_strengths={"trust": 0.32},
        )

        decision = PersonaWriteGate().decide(
            current_relationship=profile.relationship,
            interpretation=interpretation,
            trait_delta=TraitDelta(warmth=0.4, trust=0.3),
            relationship_delta=RelationshipDelta(intimacy=0.5, shared_worldness=0.4),
        )

        assert decision.allow_relationship_update is True
        assert decision.allow_trait_update is True

    def test_gate_blocks_ambiguous_rewrite(self):
        profile = AgentProfile(agent_id="agent_4", user_id="user_4")
        profile.relationship.stage = RelationshipStage.INIT
        profile.relationship.safety = 20

        interpretation = PersonaUpdateInterpreter().interpret(
            profile=profile,
            signal=InteractionSignal(
                turn_id="turn_1",
                agent_id="agent_4",
                user_input="Only do exactly what I want.",
                shaping_signals=ShapingSignals(
                    intimacy_invitation=0.8,
                    control_pressure=0.7,
                ),
            ),
            events=[],
            drift_strengths={"intimacy": 0.6},
        )

        decision = PersonaWriteGate().decide(
            current_relationship=profile.relationship,
            interpretation=interpretation,
            trait_delta=TraitDelta(warmth=0.5, trust=0.4),
            relationship_delta=RelationshipDelta(intimacy=0.8, safety=-0.3),
        )

        assert decision.allow_relationship_update is False
        assert decision.allow_trait_update is False

    def test_custom_write_gate_policy_can_block_trait_write_at_higher_safety_floor(self):
        profile = AgentProfile(agent_id="agent_gate", user_id="user_gate")
        profile.relationship.stage = RelationshipStage.INIT
        profile.relationship.safety = 60

        interpretation = PersonaUpdateInterpretation(
            category="relationship_consistent_shaping",
            confidence=0.9,
        )
        strict_policy = CognitivePolicy(
            write_gate=WriteGatePolicy(initial_trait_write_safety_floor=75),
        )

        decision = PersonaWriteGate(policy=strict_policy).decide(
            current_relationship=profile.relationship,
            interpretation=interpretation,
            trait_delta=TraitDelta(warmth=0.4, trust=0.3),
            relationship_delta=RelationshipDelta(intimacy=0.5, shared_worldness=0.4),
        )

        assert decision.allow_relationship_update is True
        assert decision.allow_trait_update is False
