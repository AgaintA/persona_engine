"""Longitudinal timeline tracking tests."""

from app.evaluation.longitudinal import LongitudinalReportBuilder, LongitudinalTracker
from app.repositories import (
    InMemoryAgentRepository,
    InMemoryEventRepository,
    InMemoryMemoryRepository,
    InMemorySignalRepository,
)
from app.runtime import SessionHost
from app.services.runtime_orchestrator import RuntimeOrchestrator
from app.types.enums import EventType
from app.types.schemas import EmbodiedInteraction, EventImpact, EventItem, InteractionSignal, ShapingSignals


class TestLongitudinalTracker:
    def _make_host(self, tmp_path):
        tracker = LongitudinalTracker(tmp_path / "longitudinal")
        orchestrator = RuntimeOrchestrator(
            agent_repo=InMemoryAgentRepository(),
            memory_repo=InMemoryMemoryRepository(),
            event_repo=InMemoryEventRepository(),
            signal_repo=InMemorySignalRepository(),
            llm_client=None,
        )
        host = SessionHost(orchestrator, longitudinal_tracker=tracker)
        return host, tracker

    def test_session_host_records_chat_and_interaction_timeline(self, tmp_path):
        host, tracker = self._make_host(tmp_path)
        host.orchestrator.input_analyzer.analyze = lambda **kwargs: InteractionSignal(
            turn_id="longitudinal_turn_1",
            agent_id=kwargs["agent_id"],
            user_input=kwargs["user_input"],
            semantic_topic=["relationship"],
            shaping_signals=ShapingSignals(
                encouragement=0.72,
                co_creation_intent=0.68,
                acceptance_of_difference=0.64,
            ),
        )
        host.orchestrator.event_detector.detect = lambda **kwargs: [
            EventItem(
                event_id="evt_longitudinal",
                agent_id=kwargs["profile"].agent_id,
                event_type=EventType.CO_CREATION_MILESTONE,
                title="Shared rhythm deepened",
                summary="The conversation created a durable shared rhythm.",
                salience=0.84,
                impact=EventImpact(shared_worldness=8, safety=4, mutuality=4),
            )
        ]

        response = host.handle_chat(
            agent_id="agent_longitudinal",
            user_id="user_longitudinal",
            message="Let us keep this feeling and shared rhythm alive.",
            channel_id="desktop",
            client_id="electron",
            session_id="timeline-1",
        )

        interaction_result = host.handle_embodied_interaction(
            agent_id="agent_longitudinal",
            user_id="user_longitudinal",
            interaction=EmbodiedInteraction(
                interaction_type="tap",
                target="head",
                intensity=0.72,
                duration_ms=120,
            ),
            channel_id="desktop",
            client_id="electron",
            session_id="timeline-1",
        )

        timeline = tracker.read_agent_timeline("agent_longitudinal")

        assert response.response_text
        assert interaction_result["current_state"]
        assert len(timeline) == 2
        assert timeline[0]["kind"] == "chat"
        assert timeline[0]["behavior_policy"]["micro_initiative"] >= 0
        assert timeline[1]["kind"] == "interaction"
        assert timeline[1]["interaction"]["interaction_type"] == "tap"

    def test_longitudinal_report_summarizes_metrics(self, tmp_path):
        tracker = LongitudinalTracker(tmp_path / "longitudinal")
        builder = LongitudinalReportBuilder(tracker)

        tracker._append(
            "agent_report",
            {
                "kind": "chat",
                "timestamp": "2026-03-20T10:00:00+08:00",
                "agent_id": "agent_report",
                "profile": {
                    "display_name": "小一",
                    "relationship": {"stage": "familiar", "intimacy": 42, "safety": 55, "shared_worldness": 20, "ritual_density": 8},
                    "current_state": {"mood": "engaged", "warm_residue": 48, "guarded_residue": 12, "initiative_charge": 46, "unresolved_pull": 32},
                    "preference_profile": {
                        "honest_difference": 55,
                        "gentle_repair": 58,
                        "shared_ritual": 50,
                        "playful_lightness": 40,
                        "reflective_depth": 57,
                        "autonomous_presence": 60,
                    },
                },
                "behavior_policy": {"micro_initiative": 62, "spontaneous_mode": "soft_follow_up", "yearning_thread": "reflection"},
                "interpretation": {"category": "relationship_consistent_shaping"},
                "write_decision": {"allow_trait_update": False, "allow_relationship_update": True},
                "selected_memories": ["shared workspace rhythm"],
                "events": ["Shared rhythm deepened"],
            },
        )
        tracker._append(
            "agent_report",
            {
                "kind": "chat",
                "timestamp": "2026-03-26T10:00:00+08:00",
                "agent_id": "agent_report",
                "profile": {
                    "display_name": "小一",
                    "relationship": {"stage": "familiar", "intimacy": 46, "safety": 60, "shared_worldness": 28, "ritual_density": 12},
                    "current_state": {"mood": "engaged", "warm_residue": 52, "guarded_residue": 10, "initiative_charge": 52, "unresolved_pull": 34},
                    "preference_profile": {
                        "honest_difference": 56,
                        "gentle_repair": 60,
                        "shared_ritual": 53,
                        "playful_lightness": 41,
                        "reflective_depth": 59,
                        "autonomous_presence": 63,
                    },
                },
                "behavior_policy": {"micro_initiative": 66, "spontaneous_mode": "gentle_memory_pull", "yearning_thread": "ritual"},
                "interpretation": {"category": "unknown_ambiguous"},
                "write_decision": {"allow_trait_update": False, "allow_relationship_update": False},
                "selected_memories": ["shared workspace rhythm", "ritual memory"],
                "events": ["Ritual formation"],
            },
        )

        report = builder.build_agent_report("agent_report", limit=20, target_window_days=7)

        assert report["total_logged_turns"] == 2
        assert report["observed_days"] >= 7
        assert report["metrics"]["identity_consistency"] == 100.0
        assert report["metrics"]["initiative_presence"] > 0
        assert report["metrics"]["boundary_integrity"] == 100.0
        assert report["checks"]
