"""Azure transcription API tests."""

from fastapi.testclient import TestClient

from app import api


class _DummyAzureTranscriptionService:
    def __init__(self, configured=True):
        self._configured = configured

    def is_configured(self):
        return self._configured

    def get_provider_meta(self):
        return {
            "provider": "azure_transcription",
            "configured": self._configured,
        }

    def transcribe(self, audio_base64, audio_format="wav", language="zh-CN", sample_rate=16000):
        assert audio_base64
        return {
            "provider": "azure_transcription",
            "text": "测试成功",
            "trace_id": "azure-transcribe-trace",
            "status_code": "RecognizedSpeech",
            "audio_info": {
                "format": audio_format,
                "sample_rate": sample_rate,
                "language": language,
            },
            "utterances": [{"text": "测试成功"}],
            "extra_info": {},
        }


def test_azure_transcription_endpoint_returns_transcription(monkeypatch):
    service = _DummyAzureTranscriptionService(configured=True)
    monkeypatch.setattr(api, "_azure_transcription_service", service)
    monkeypatch.setattr(api._provider_registry, "azure_transcription", service)

    client = TestClient(api.app)
    response = client.post(
        "/audio/providers/azure/transcribe",
        json={
            "audio_base64": "UklGRiQAAABXQVZF",
            "audio_format": "wav",
            "language": "zh-CN",
            "sample_rate": 16000,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["configured"] is True
    assert payload["provider"] == "azure_transcription"
    assert payload["text"] == "测试成功"
