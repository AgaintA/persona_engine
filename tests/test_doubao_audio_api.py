"""Doubao audio API tests."""

from app import api
from app.api import DoubaoSpeechRequest, doubao_speak, doubao_speech_status


class TestDoubaoAudioApi:
    def test_doubao_status_returns_provider_meta(self):
        response = doubao_speech_status()

        assert response["provider"] == "doubao_speech"
        assert "configured" in response

    def test_doubao_speak_returns_proxy_payload(self, monkeypatch):
        monkeypatch.setattr(api._doubao_speech_service, "is_configured", lambda: True)
        monkeypatch.setattr(
            api._doubao_speech_service,
            "synthesize",
            lambda text, voice_hint: {
                "provider": "doubao_speech",
                "format": "mp3",
                "mime_type": "audio/mpeg",
                "audio_data_url": "data:audio/mpeg;base64,AAAA",
                "trace_id": "trace-api",
                "extra_info": {"duration": "123"},
            },
        )

        response = doubao_speak(DoubaoSpeechRequest(text="hello", voice_hint={"mood": "calm"}))

        assert response.provider == "doubao_speech"
        assert response.configured is True
        assert response.audio_data_url.startswith("data:audio/mpeg;base64,")
