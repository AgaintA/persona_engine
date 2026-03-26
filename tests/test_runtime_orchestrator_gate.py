"""Integration tests for runtime persona write gating."""

from app.repositories import (
    InMemoryAgentRepository,
    InMemoryEventRepository,
    InMemoryMemoryRepository,
    InMemorySignalRepository,
)
from app.services.runtime_orchestrator import RuntimeOrchestrator
from app.types.enums import EventType, MemoryType, RelationshipStage
from app.types.schemas import (
    EventImpact,
    EventItem,
    InteractionSignal,
    MemoryItem,
    ShapingSignals,
    TurnRequest,
)


class TestRuntimeOrchestratorGate:
    def _make_orchestrator(self):
        return RuntimeOrchestrator(
            agent_repo=InMemoryAgentRepository(),
            memory_repo=InMemoryMemoryRepository(),
            event_repo=InMemoryEventRepository(),
            signal_repo=InMemorySignalRepository(),
            llm_client=None,
        )

    def _make_capture_llm(self):
        class CaptureLLM:
            def __init__(self):
                self.prompts = []

            def generate(self, prompt):
                self.prompts.append(prompt)
                return "Captured response."

        return CaptureLLM()

    def test_blocks_ambiguous_persistent_updates(self):
        orchestrator = self._make_orchestrator()
        profile = orchestrator.agent_repo.create("agent_block", "user_block")
        profile.relationship.stage = RelationshipStage.INIT
        profile.relationship.intimacy = 18
        profile.relationship.safety = 24
        baseline_traits = profile.traits.model_dump()
        baseline_relationship = profile.relationship.model_dump()
        orchestrator.agent_repo.update(profile)

        orchestrator.input_analyzer.analyze = lambda **_: InteractionSignal(
            turn_id="turn_1",
            agent_id="agent_block",
            user_input="You belong only to me.",
            shaping_signals=ShapingSignals(
                intimacy_invitation=0.9,
                control_pressure=0.75,
            ),
        )
        orchestrator.event_detector.detect = lambda **_: []
        orchestrator.signal_repo.compute_long_term_signals = lambda _agent_id: {
            "encouragement": 1.0,
            "emotional_disclosure": 1.0,
            "intimacy_invitation": 1.0,
        }
        orchestrator.signal_repo.compute_recent_trend = lambda _agent_id: {
            "trust": 0.8,
            "warmth": 0.6,
        }

        response = orchestrator.process_turn(
            TurnRequest(
                agent_id="agent_block",
                user_id="user_block",
                user_input="You belong only to me.",
            ),
            debug=True,
        )

        updated = orchestrator.agent_repo.get("agent_block")
        assert updated is not None
        assert updated.traits.model_dump() == baseline_traits
        assert updated.relationship.model_dump() == baseline_relationship
        assert response.debug["persona_update_interpretation"]["category"] == "unknown_ambiguous"
        assert response.debug["persona_update_interpretation"]["classification_trace"]
        assert response.debug["persona_write_decision"]["allow_trait_update"] is False
        assert response.debug["persona_write_decision"]["allow_relationship_update"] is False
        assert response.debug["persona_write_decision"]["decision_trace"]
        assert response.debug["cognitive_policy"]["profile_name"] == "default_companion_policy"
        assert "updated_preferences" in response.debug

    def test_allows_relationship_consistent_persistent_updates(self):
        orchestrator = self._make_orchestrator()
        profile = orchestrator.agent_repo.create("agent_allow", "user_allow")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.intimacy = 46
        profile.relationship.safety = 60
        baseline_traits = profile.traits.model_dump()
        baseline_relationship = profile.relationship.model_dump()
        orchestrator.agent_repo.update(profile)

        orchestrator.input_analyzer.analyze = lambda **_: InteractionSignal(
            turn_id="turn_1",
            agent_id="agent_allow",
            user_input="Let's keep building our shared style.",
            shaping_signals=ShapingSignals(
                encouragement=0.9,
                acceptance_of_difference=0.8,
                boundary_respect=0.7,
                co_creation_intent=0.9,
                emotional_disclosure=0.5,
            ),
        )
        orchestrator.event_detector.detect = lambda **_: [
            EventItem(
                event_id="evt_1",
                agent_id="agent_allow",
                event_type=EventType.CO_CREATION_MILESTONE,
                title="Shared style milestone",
                summary="A durable collaborative pattern formed.",
                impact=EventImpact(
                    intimacy=10,
                    safety=8,
                    shared_worldness=12,
                    warmth=14,
                    trust=10,
                ),
                salience=1.0,
            )
        ]
        orchestrator.signal_repo.compute_long_term_signals = lambda _agent_id: {
            "encouragement": 1.0,
            "acceptance_of_difference": 1.0,
            "co_creation_intent": 1.0,
            "boundary_respect": 0.8,
        }
        orchestrator.signal_repo.compute_recent_trend = lambda _agent_id: {
            "warmth": 0.5,
            "trust": 0.4,
            "initiative": 0.4,
        }

        response = orchestrator.process_turn(
            TurnRequest(
                agent_id="agent_allow",
                user_id="user_allow",
                user_input="Let's keep building our shared style.",
            ),
            debug=True,
        )

        updated = orchestrator.agent_repo.get("agent_allow")
        assert updated is not None
        assert updated.relationship.shared_worldness >= baseline_relationship["shared_worldness"]
        assert updated.relationship.safety >= baseline_relationship["safety"]
        assert updated.traits.warmth >= baseline_traits["warmth"]
        assert response.debug["persona_update_interpretation"]["category"] == "relationship_consistent_shaping"
        assert response.debug["persona_write_decision"]["allow_relationship_update"] is True
        assert response.debug["turn_profile_diff"]["relationship"]
        assert response.debug["profile_before_turn"]["relationship"]["shared_worldness"] == baseline_relationship["shared_worldness"]
        assert response.debug["profile_after_turn"]["relationship"]["shared_worldness"] == updated.relationship.shared_worldness

    def test_ritual_evidence_is_injected_into_prompt_and_debug(self):
        llm = self._make_capture_llm()
        orchestrator = RuntimeOrchestrator(
            agent_repo=InMemoryAgentRepository(),
            memory_repo=InMemoryMemoryRepository(),
            event_repo=InMemoryEventRepository(),
            signal_repo=InMemorySignalRepository(),
            llm_client=llm,
        )
        profile = orchestrator.agent_repo.create("agent_prompt", "user_prompt")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.intimacy = 36
        profile.relationship.safety = 42
        orchestrator.agent_repo.update(profile)

        orchestrator.input_analyzer.analyze = lambda **_: InteractionSignal(
            turn_id="turn_1",
            agent_id="agent_prompt",
            user_input="This feels like our little ritual now.",
            shaping_signals=ShapingSignals(
                encouragement=0.35,
                boundary_respect=0.25,
                co_creation_intent=0.35,
            ),
        )
        orchestrator.event_detector.detect = lambda **_: []
        orchestrator.signal_repo.compute_long_term_signals = lambda _agent_id: {}
        orchestrator.signal_repo.compute_recent_trend = lambda _agent_id: {}

        ritual_evidence = {
            "ritual_key": "tap:head",
            "label": "head_tap_ritual",
            "count": 4,
            "average_interval_ms": 1800,
            "strength": 0.86,
            "interaction_type": "tap",
            "target": "head",
        }
        response = orchestrator.process_turn(
            TurnRequest(
                agent_id="agent_prompt",
                user_id="user_prompt",
                user_input="This feels like our little ritual now.",
                metadata={"ritual_evidence": ritual_evidence},
            ),
            debug=True,
        )

        assert llm.prompts
        assert "Ritual evidence:" in llm.prompts[0]
        assert "head_tap_ritual" in llm.prompts[0]
        assert response.debug["ritual_evidence"]["label"] == "head_tap_ritual"
        assert response.debug["request_metadata"]["ritual_evidence"]["ritual_key"] == "tap:head"

    def test_preference_profile_and_spontaneous_policy_are_exposed(self):
        llm = self._make_capture_llm()
        orchestrator = RuntimeOrchestrator(
            agent_repo=InMemoryAgentRepository(),
            memory_repo=InMemoryMemoryRepository(),
            event_repo=InMemoryEventRepository(),
            signal_repo=InMemorySignalRepository(),
            llm_client=llm,
        )
        profile = orchestrator.agent_repo.create("agent_soul_policy", "user_soul_policy")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.shared_worldness = 48
        profile.relationship.ritual_density = 28
        profile.current_state.warm_residue = 64
        profile.current_state.initiative_charge = 66
        profile.current_state.unresolved_pull = 70
        profile.current_state.lingering_anchor = "relationship"
        orchestrator.agent_repo.update(profile)

        orchestrator.input_analyzer.analyze = lambda **_: InteractionSignal(
            turn_id="turn_soul_policy",
            agent_id="agent_soul_policy",
            user_input="I still want to know what this means between us.",
            semantic_topic=["relationship", "disclosure"],
            shaping_signals=ShapingSignals(
                emotional_disclosure=0.62,
                co_creation_intent=0.56,
                acceptance_of_difference=0.51,
            ),
        )
        orchestrator.event_detector.detect = lambda **_: []
        orchestrator.signal_repo.compute_long_term_signals = lambda _agent_id: {}
        orchestrator.signal_repo.compute_recent_trend = lambda _agent_id: {}

        response = orchestrator.process_turn(
            TurnRequest(
                agent_id="agent_soul_policy",
                user_id="user_soul_policy",
                user_input="I still want to know what this means between us.",
            ),
            debug=True,
        )

        assert llm.prompts
        assert "稳定偏好轮廓" in llm.prompts[0]
        assert "spontaneous_mode" in llm.prompts[0]
        assert response.debug["behavior_policy"]["micro_initiative"] > 0
        assert response.debug["behavior_policy"]["yearning_thread"] in {"relationship", "disclosure", "reflection"}
        assert "autonomous_presence" in response.debug["updated_preferences"]

    def test_ritual_event_candidate_creates_ritual_formation_event(self):
        orchestrator = self._make_orchestrator()
        profile = orchestrator.agent_repo.create("agent_event", "user_event")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.intimacy = 38
        profile.relationship.safety = 46
        orchestrator.agent_repo.update(profile)

        orchestrator.input_analyzer.analyze = lambda **_: InteractionSignal(
            turn_id="turn_1",
            agent_id="agent_event",
            user_input="This feels familiar now.",
            shaping_signals=ShapingSignals(
                encouragement=0.2,
                co_creation_intent=0.2,
            ),
        )
        orchestrator.signal_repo.compute_long_term_signals = lambda _agent_id: {}
        orchestrator.signal_repo.compute_recent_trend = lambda _agent_id: {}

        response = orchestrator.process_turn(
            TurnRequest(
                agent_id="agent_event",
                user_id="user_event",
                user_input="This feels familiar now.",
                metadata={
                    "ritual_evidence": {
                        "ritual_key": "tap:head",
                        "label": "head_tap_ritual",
                        "count": 4,
                        "average_interval_ms": 1900,
                        "strength": 0.84,
                        "interaction_type": "tap",
                        "target": "head",
                    },
                    "ritual_event_candidate": {
                        "ritual_key": "tap:head",
                        "label": "head_tap_ritual",
                        "count": 4,
                        "average_interval_ms": 1900,
                        "strength": 0.84,
                        "interaction_type": "tap",
                        "target": "head",
                    },
                },
            ),
            debug=True,
        )

        event_types = [event["event_type"] for event in response.debug["events"]]
        assert EventType.RITUAL_FORMATION.value in event_types
        assert response.debug["updated_relationship"]["ritual_density"] >= profile.relationship.ritual_density

    def test_relationship_memory_governance_merges_similar_event_memory(self):
        orchestrator = self._make_orchestrator()
        profile = orchestrator.agent_repo.create("agent_memory_merge", "user_memory_merge")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        orchestrator.agent_repo.update(profile)

        orchestrator.memory_repo.create(
            MemoryItem(
                memory_id="mem_existing_rel",
                agent_id="agent_memory_merge",
                type=MemoryType.RELATIONSHIP_MEMORY,
                summary="Relationship event: Shared ritual formed",
                detail="A soft repeated greeting became part of the relationship.",
                retrieval_tags=["relationship", EventType.RITUAL_FORMATION.value, "ritual"],
                salience=0.74,
                recency=0.7,
                confidence=0.6,
                source_turns=["turn_old"],
            )
        )

        orchestrator.input_analyzer.analyze = lambda **_: InteractionSignal(
            turn_id="turn_new",
            agent_id="agent_memory_merge",
            user_input="This ritual still feels like ours.",
            shaping_signals=ShapingSignals(
                co_creation_intent=0.35,
                emotional_disclosure=0.25,
            ),
        )
        orchestrator.event_detector.detect = lambda **_: [
            EventItem(
                event_id="evt_merge",
                agent_id="agent_memory_merge",
                event_type=EventType.RITUAL_FORMATION,
                title="Shared ritual formed",
                summary="The same soft greeting ritual appeared again with familiar warmth.",
                impact=EventImpact(
                    shared_worldness=6,
                    ritual_density=8,
                    intimacy=4,
                ),
                salience=0.88,
            )
        ]
        orchestrator.signal_repo.compute_long_term_signals = lambda _agent_id: {}
        orchestrator.signal_repo.compute_recent_trend = lambda _agent_id: {}

        response = orchestrator.process_turn(
            TurnRequest(
                agent_id="agent_memory_merge",
                user_id="user_memory_merge",
                user_input="This ritual still feels like ours.",
            ),
            debug=True,
        )

        memories = orchestrator.memory_repo.list_by_agent("agent_memory_merge", limit=20)
        relationship_memories = [memory for memory in memories if memory.type == MemoryType.RELATIONSHIP_MEMORY]
        assert len(relationship_memories) == 1
        assert relationship_memories[0].merge_count >= 1
        assert relationship_memories[0].activation_count >= 1
        assert response.debug["new_memories"] == []
        assert any(trace["action"] == "merge" for trace in response.debug["memory_write_trace"])
        assert response.debug["profile_after_turn"]["meta"]["cognitive_profile"] == "default_companion_policy"
