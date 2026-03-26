"""Backend provider registry for runtime-level audio services."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .audio_host import AudioHost
from .azure_speech_service import AzureSpeechService
from .azure_transcription_service import AzureTranscriptionService
from .doubao_speech_service import DoubaoSpeechService
from .doubao_transcription_service import DoubaoTranscriptionService
from .minimax_speech_service import MiniMaxSpeechService


@dataclass
class ProviderRegistry:
    """Aggregate provider capabilities behind a single runtime-facing API."""

    azure_speech: AzureSpeechService
    azure_transcription: AzureTranscriptionService
    minimax_speech: MiniMaxSpeechService
    doubao_speech: DoubaoSpeechService
    doubao_transcription: DoubaoTranscriptionService

    @staticmethod
    def _decorate_meta(
        meta: dict[str, Any],
        *,
        category: str,
        display_name: str,
        transport: str,
        capabilities: list[str],
    ) -> dict[str, Any]:
        payload = dict(meta or {})
        payload.setdefault("category", category)
        payload.setdefault("display_name", display_name)
        payload.setdefault("transport", transport)
        payload.setdefault("capabilities", capabilities)
        return payload

    def resolve_default_speech_provider(self) -> str:
        if self.azure_speech.is_configured():
            return "azure_speech"
        if self.minimax_speech.is_configured():
            return "minimax_speech"
        if self.doubao_speech.is_configured():
            return "doubao_speech"
        return "browser_speech"

    def create_audio_host(self) -> AudioHost:
        return AudioHost(default_provider=self.resolve_default_speech_provider())

    def get_audio_provider_statuses(self) -> dict[str, Any]:
        return {
            "default_provider": self.resolve_default_speech_provider(),
            "providers": {
                "browser_speech": self._decorate_meta(
                    {
                        "provider": "browser_speech",
                        "configured": True,
                    },
                    category="speech",
                    display_name="Browser speech",
                    transport="frontend_native",
                    capabilities=["preview", "fallback"],
                ),
                "azure_speech": self._decorate_meta(
                    self.azure_speech.get_provider_meta(),
                    category="speech",
                    display_name="Azure speech",
                    transport="azure_sdk",
                    capabilities=["preview", "word_timestamps", "viseme", "blend_shapes"],
                ),
                "azure_transcription": self._decorate_meta(
                    self.azure_transcription.get_provider_meta(),
                    category="transcription",
                    display_name="Azure transcription",
                    transport="azure_sdk",
                    capabilities=["mic_upload", "single_turn"],
                ),
                "minimax_speech": self._decorate_meta(
                    self.minimax_speech.get_provider_meta(),
                    category="speech",
                    display_name="MiniMax speech",
                    transport="http_proxy",
                    capabilities=["preview"],
                ),
                "doubao_speech": self._decorate_meta(
                    self.doubao_speech.get_provider_meta(),
                    category="speech",
                    display_name="Doubao speech",
                    transport="http_proxy",
                    capabilities=["preview", "subtitle_attempt"],
                ),
                "browser_transcription": self._decorate_meta(
                    {
                        "provider": "browser_transcription",
                        "configured": True,
                    },
                    category="transcription",
                    display_name="Browser transcription",
                    transport="frontend_native",
                    capabilities=["fallback", "single_turn"],
                ),
                "doubao_transcription": self._decorate_meta(
                    self.doubao_transcription.get_provider_meta(),
                    category="transcription",
                    display_name="Doubao transcription",
                    transport="http_proxy",
                    capabilities=["mic_upload", "single_turn"],
                ),
            },
        }

    def get_speech_service(self, provider: str):
        services = {
            "azure_speech": self.azure_speech,
            "minimax_speech": self.minimax_speech,
            "doubao_speech": self.doubao_speech,
        }
        return services[provider]
