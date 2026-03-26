"""Runtime container tests."""

from app.runtime import ProviderRegistry, RuntimeContainer
from app.types.enums import Mood, RelationshipStage
from app.types.schemas import AgentProfile


class DummyProvider:
    def __init__(self, provider: str, configured: bool):
        self.provider = provider
        self.configured = configured

    def is_configured(self):
        return self.configured

    def get_provider_meta(self):
        return {
            "provider": self.provider,
            "configured": self.configured,
        }


class TestRuntimeContainer:
    def test_build_audio_intent_uses_registry_default_provider(self):
        registry = ProviderRegistry(
            azure_speech=DummyProvider("azure_speech", True),
            azure_transcription=DummyProvider("azure_transcription", True),
            minimax_speech=DummyProvider("minimax_speech", False),
            doubao_speech=DummyProvider("doubao_speech", False),
            doubao_transcription=DummyProvider("doubao_transcription", False),
        )
        container = RuntimeContainer(
            provider_registry=registry,
            use_sqlite=False,
            use_mock_llm=True,
        )
        profile = AgentProfile(agent_id="agent_runtime", user_id="user_runtime")
        profile.current_state.mood = Mood.ENGAGED
        profile.relationship.stage = RelationshipStage.FAMILIAR

        intent = container.build_audio_intent(profile, "Hello from runtime container.")

        assert intent["provider"] == "azure_speech"
        assert intent["voice_hint"]["mood"] == Mood.ENGAGED.value

    def test_reset_discards_lazy_runtime_state(self):
        container = RuntimeContainer(use_sqlite=False, use_mock_llm=True)
        first_host = container.get_session_host()

        container.reset()
        second_host = container.get_session_host()

        assert first_host is not second_host
