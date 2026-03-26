"""Doubao transcription service tests."""

from app.runtime import DoubaoTranscriptionService


class DummyResponse:
    def __init__(self, payload, headers=None):
        self._payload = payload
        self.status_code = 200
        self.headers = headers or {}

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class DummySession:
    def __init__(self, payload, headers=None):
        self.payload = payload
        self.headers_payload = headers or {}
        self.calls = []

    def post(self, url, headers, json, timeout):
        self.calls.append({
            "url": url,
            "headers": headers,
            "json": json,
            "timeout": timeout,
        })
        return DummyResponse(self.payload, self.headers_payload)


class TestDoubaoTranscriptionService:
    def test_transcribe_returns_text_payload(self):
        session = DummySession(
            {
                "audio_info": {"duration": 2499},
                "result": {
                    "text": "关闭透传。",
                    "utterances": [{"text": "关闭透传。"}],
                },
            },
            headers={
                "X-Api-Status-Code": "20000000",
                "X-Tt-Logid": "logid-123",
            },
        )
        service = DoubaoTranscriptionService(
            app_id="appid",
            token="token",
            session=session,
        )

        result = service.transcribe("QUJDRA==", audio_format="wav", language="zh-CN")

        assert result["provider"] == "doubao_transcription"
        assert result["text"] == "关闭透传。"
        assert result["trace_id"] == "logid-123"
        assert session.calls[0]["url"].endswith("/api/v3/auc/bigmodel/recognize/flash")
        assert session.calls[0]["headers"]["X-Api-Resource-Id"] == "volc.bigasr.auc_turbo"

    def test_get_provider_meta_reflects_configuration(self):
        service = DoubaoTranscriptionService(app_id="appid", token="token")

        meta = service.get_provider_meta()

        assert meta["provider"] == "doubao_transcription"
        assert meta["configured"] is True
