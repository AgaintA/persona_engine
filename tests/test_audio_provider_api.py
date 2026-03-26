"""Aggregate audio provider API tests."""

from app import api
from app.api import audio_provider_status


class TestAudioProviderApi:
    def test_audio_provider_status_returns_aggregate_payload(self, monkeypatch):
        monkeypatch.setattr(api._azure_speech_service, "get_provider_meta", lambda: {
            "provider": "azure_speech",
            "configured": True,
        })
        monkeypatch.setattr(api._minimax_speech_service, "get_provider_meta", lambda: {
            "provider": "minimax_speech",
            "configured": True,
        })
        monkeypatch.setattr(api._doubao_speech_service, "get_provider_meta", lambda: {
            "provider": "doubao_speech",
            "configured": False,
        })
        monkeypatch.setattr(api, "_resolve_audio_default_provider", lambda: "azure_speech")

        response = audio_provider_status()

        assert response["default_provider"] == "azure_speech"
        assert response["providers"]["browser_speech"]["configured"] is True
        assert response["providers"]["browser_speech"]["category"] == "speech"
        assert response["providers"]["azure_speech"]["configured"] is True
        assert response["providers"]["azure_speech"]["display_name"] == "Azure speech"
        assert response["providers"]["minimax_speech"]["configured"] is True
        assert response["providers"]["doubao_speech"]["configured"] is False
