"""Integration tests for SQLite repositories."""

from app.repositories import (
    SQLiteAgentRepository,
    SQLiteEventRepository,
    SQLiteMemoryRepository,
    SQLiteSignalRepository,
)
from app.runtime import SessionHost
from app.services.runtime_orchestrator import RuntimeOrchestrator
from app.types.schemas import TurnRequest


class TestSQLiteIntegration:
    def test_runtime_orchestrator_with_sqlite_repositories(self):
        """Runtime orchestrator should work with SQLite-backed stores."""
        agent_repo = SQLiteAgentRepository(":memory:")
        memory_repo = SQLiteMemoryRepository(":memory:")
        event_repo = SQLiteEventRepository(":memory:")
        signal_repo = SQLiteSignalRepository(":memory:")

        orchestrator = RuntimeOrchestrator(
            agent_repo=agent_repo,
            memory_repo=memory_repo,
            event_repo=event_repo,
            signal_repo=signal_repo,
            llm_client=None,
        )

        response = orchestrator.process_turn(
            TurnRequest(
                agent_id="agent_sqlite",
                user_id="user_sqlite",
                user_input="我们一起梳理一下这个问题",
            )
        )

        assert response.response_text
        profile = agent_repo.get("agent_sqlite")
        assert profile is not None
        assert profile.meta.total_turns == 1
        assert profile.meta.cognitive_profile == "default_companion_policy"
        assert profile.current_state.warm_residue >= 0
        assert profile.current_state.initiative_charge >= 0
        assert signal_repo.get(response.turn_id) is not None

    def test_sqlite_profile_identity_persists(self):
        agent_repo = SQLiteAgentRepository(":memory:")
        memory_repo = SQLiteMemoryRepository(":memory:")
        event_repo = SQLiteEventRepository(":memory:")
        signal_repo = SQLiteSignalRepository(":memory:")

        orchestrator = RuntimeOrchestrator(
            agent_repo=agent_repo,
            memory_repo=memory_repo,
            event_repo=event_repo,
            signal_repo=signal_repo,
            llm_client=None,
        )
        host = SessionHost(orchestrator)

        host.update_profile(
            agent_id="agent_sqlite_identity",
            user_id="user_sqlite_identity",
            display_name="小一",
            persona_card={
                "age": 23,
                "occupation": "插画师",
            },
        )

        profile = agent_repo.get("agent_sqlite_identity")
        assert profile is not None
        assert profile.display_name == "小一"
        assert profile.persona_card.age == 23
        assert profile.persona_card.occupation == "插画师"

    def test_sqlite_preference_profile_persists(self):
        agent_repo = SQLiteAgentRepository(":memory:")
        profile = agent_repo.create("agent_sqlite_pref", "user_sqlite_pref")
        profile.preference_profile.shared_ritual = 67
        profile.preference_profile.autonomous_presence = 71
        agent_repo.update(profile)

        restored = agent_repo.get("agent_sqlite_pref")
        assert restored is not None
        assert restored.preference_profile.shared_ritual == 67
        assert restored.preference_profile.autonomous_presence == 71
