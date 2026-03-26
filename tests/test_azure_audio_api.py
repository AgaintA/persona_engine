"""Azure audio API tests."""

from app import api
from app.api import AzureSpeechRequest, azure_speak, azure_speech_status


class TestAzureAudioApi:
    def test_azure_status_returns_provider_meta(self):
        response = azure_speech_status()

        assert response["provider"] == "azure_speech"
        assert "configured" in response

    def test_azure_speak_returns_proxy_payload(self, monkeypatch):
        monkeypatch.setattr(api._azure_speech_service, "is_configured", lambda: True)
        monkeypatch.setattr(
            api._azure_speech_service,
            "synthesize",
            lambda text, voice_hint: {
                "provider": "azure_speech",
                "format": "mp3",
                "mime_type": "audio/mpeg",
                "audio_data_url": "data:audio/mpeg;base64,AAAA",
                "trace_id": "trace-api",
                "extra_info": {"words": [{"text": "hello", "start_time": 0, "end_time": 100}]},
            },
        )

        response = azure_speak(AzureSpeechRequest(text="hello", voice_hint={"mood": "calm"}))

        assert response.provider == "azure_speech"
        assert response.configured is True
        assert response.audio_data_url.startswith("data:audio/mpeg;base64,")
