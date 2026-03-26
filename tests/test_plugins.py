"""Tests for the lightweight plugin hook layer."""

from app.plugins import (
    AfterResponseHookResult,
    BeforeInputAnalyzeHookResult,
    BeforePersistPersonaHookResult,
    PersonaPlugin,
    PluginManager,
)
from app.repositories import (
    InMemoryAgentRepository,
    InMemoryEventRepository,
    InMemoryMemoryRepository,
    InMemorySignalRepository,
)
from app.runtime import SessionHost
from app.services.runtime_orchestrator import RuntimeOrchestrator
from app.types.enums import EventType, RelationshipStage
from app.types.schemas import EventImpact, EventItem, InteractionSignal, ShapingSignals, TurnRequest


class EchoPlugin(PersonaPlugin):
    name = "echo_plugin"

    def before_input_analyze(self, request, profile):
        return BeforeInputAnalyzeHookResult(
            user_input=f"[plugin]{request.user_input}",
            metadata_updates={"plugin_seen": True},
            debug={"channel_id": request.metadata.get("channel_id")},
        )

    def after_response(self, response_text, **kwargs):
        return AfterResponseHookResult(suffix=" [plugin]")


class ConservativeWritePlugin(PersonaPlugin):
    name = "conservative_write_plugin"

    def before_persist_persona(self, **kwargs):
        return BeforePersistPersonaHookResult(
            block_relationship_update=True,
            audit_notes=["blocked relationship persistence for review"],
        )


class TestPlugins:
    def test_plugin_can_adjust_input_and_response_with_debug_trace(self):
        analyzer_inputs = []
        plugin_manager = PluginManager([EchoPlugin()])
        orchestrator = RuntimeOrchestrator(
            agent_repo=InMemoryAgentRepository(),
            memory_repo=InMemoryMemoryRepository(),
            event_repo=InMemoryEventRepository(),
            signal_repo=InMemorySignalRepository(),
            llm_client=None,
            plugin_manager=plugin_manager,
        )
        host = SessionHost(orchestrator)

        def fake_analyze(**kwargs):
            analyzer_inputs.append(kwargs["user_input"])
            return InteractionSignal(
                turn_id="turn_plugin",
                agent_id=kwargs["agent_id"],
                user_input=kwargs["user_input"],
            )

        orchestrator.input_analyzer.analyze = fake_analyze
        orchestrator.event_detector.detect = lambda **_: []

        response = host.handle_chat(
            agent_id="agent_plugin",
            user_id="user_plugin",
            message="hello",
            debug=True,
            channel_id="desktop",
            client_id="electron",
            session_id="window-1",
        )

        assert analyzer_inputs == ["[plugin]hello"]
        assert response.response_text.endswith("[plugin]")
        assert response.debug["request_metadata"]["plugin_seen"] is True
        assert response.debug["plugin_trace"]["before_input_analyze"][0]["plugin"] == "echo_plugin"
        assert response.debug["plugin_trace"]["after_response"][0]["changed"] is True

    def test_plugin_can_only_block_persistence_not_bypass_gate(self):
        plugin_manager = PluginManager([ConservativeWritePlugin()])
        orchestrator = RuntimeOrchestrator(
            agent_repo=InMemoryAgentRepository(),
            memory_repo=InMemoryMemoryRepository(),
            event_repo=InMemoryEventRepository(),
            signal_repo=InMemorySignalRepository(),
            llm_client=None,
            plugin_manager=plugin_manager,
        )
        profile = orchestrator.agent_repo.create("agent_blocked", "user_blocked")
        profile.relationship.stage = RelationshipStage.FAMILIAR
        profile.relationship.intimacy = 46
        profile.relationship.safety = 60
        baseline_relationship = profile.relationship.model_dump()
        orchestrator.agent_repo.update(profile)

        orchestrator.input_analyzer.analyze = lambda **_: InteractionSignal(
            turn_id="turn_blocked",
            agent_id="agent_blocked",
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
                event_id="evt_plugin",
                agent_id="agent_blocked",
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
                agent_id="agent_blocked",
                user_id="user_blocked",
                user_input="Let's keep building our shared style.",
            ),
            debug=True,
        )

        updated = orchestrator.agent_repo.get("agent_blocked")
        assert updated is not None
        assert updated.relationship.model_dump() == baseline_relationship
        assert response.debug["persona_write_decision"]["allow_relationship_update"] is False
        assert "conservative_write_plugin" in response.debug["persona_write_decision"]["rationale"]
        assert response.debug["plugin_trace"]["before_persist_persona"][0]["blocked_relationship_update"] is True
