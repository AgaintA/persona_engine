"""Doubao transcription API tests."""

from app import api
from app.api import DoubaoTranscriptionRequest, doubao_transcribe, doubao_transcription_status


class TestDoubaoTranscriptionApi:
    def test_doubao_transcription_status_returns_provider_meta(self):
        response = doubao_transcription_status()

        assert response["provider"] == "doubao_transcription"
        assert "configured" in response

    def test_doubao_transcribe_returns_proxy_payload(self, monkeypatch):
        monkeypatch.setattr(api._doubao_transcription_service, "is_configured", lambda: True)
        monkeypatch.setattr(
            api._doubao_transcription_service,
            "transcribe",
            lambda **kwargs: {
                "provider": "doubao_transcription",
                "text": "测试转写",
                "utterances": [{"text": "测试转写"}],
                "audio_info": {"duration": 1200},
                "trace_id": "trace-asr",
                "status_code": "20000000",
            },
        )

        response = doubao_transcribe(DoubaoTranscriptionRequest(audio_base64="AAAA"))

        assert response.provider == "doubao_transcription"
        assert response.configured is True
        assert response.text == "测试转写"
