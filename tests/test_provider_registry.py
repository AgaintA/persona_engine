"""Provider registry tests."""

from app.runtime.provider_registry import ProviderRegistry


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


class TestProviderRegistry:
    def test_resolves_default_provider_in_priority_order(self):
        registry = ProviderRegistry(
            azure_speech=DummyProvider("azure_speech", False),
            azure_transcription=DummyProvider("azure_transcription", True),
            minimax_speech=DummyProvider("minimax_speech", True),
            doubao_speech=DummyProvider("doubao_speech", True),
            doubao_transcription=DummyProvider("doubao_transcription", False),
        )

        assert registry.resolve_default_speech_provider() == "minimax_speech"

    def test_collects_provider_statuses_with_browser_fallbacks(self):
        registry = ProviderRegistry(
            azure_speech=DummyProvider("azure_speech", True),
            azure_transcription=DummyProvider("azure_transcription", True),
            minimax_speech=DummyProvider("minimax_speech", False),
            doubao_speech=DummyProvider("doubao_speech", False),
            doubao_transcription=DummyProvider("doubao_transcription", True),
        )

        payload = registry.get_audio_provider_statuses()

        assert payload["default_provider"] == "azure_speech"
        assert payload["providers"]["browser_speech"]["configured"] is True
        assert payload["providers"]["browser_speech"]["category"] == "speech"
        assert payload["providers"]["azure_speech"]["configured"] is True
        assert payload["providers"]["azure_transcription"]["configured"] is True
        assert payload["providers"]["azure_transcription"]["category"] == "transcription"
        assert payload["providers"]["doubao_transcription"]["configured"] is True
