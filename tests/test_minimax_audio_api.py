"""MiniMax audio API tests."""

from app import api
from app.api import MiniMaxSpeechRequest, minimax_speak, minimax_speech_status


class TestMiniMaxAudioApi:
    def test_minimax_status_returns_provider_meta(self):
        response = minimax_speech_status()

        assert response["provider"] == "minimax_speech"
        assert "configured" in response

    def test_minimax_speak_returns_proxy_payload(self, monkeypatch):
        monkeypatch.setattr(api._minimax_speech_service, "is_configured", lambda: True)
        monkeypatch.setattr(
            api._minimax_speech_service,
            "synthesize",
            lambda text, voice_hint: {
                "provider": "minimax_speech",
                "format": "mp3",
                "mime_type": "audio/mpeg",
                "audio_data_url": "data:audio/mpeg;base64,AAAA",
                "trace_id": "trace-api",
                "extra_info": {"audio_length": 123},
            },
        )

        response = minimax_speak(MiniMaxSpeechRequest(text="hello", voice_hint={"mood": "calm"}))

        assert response.provider == "minimax_speech"
        assert response.configured is True
        assert response.audio_data_url.startswith("data:audio/mpeg;base64,")
