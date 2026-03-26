"""MiniMax speech service tests."""

from app.runtime import MiniMaxSpeechService


class DummyResponse:
    def __init__(self, payload):
        self._payload = payload
        self.status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class DummySession:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []
        self.headers = {}

    def post(self, url, json, timeout):
        self.calls.append({
            "url": url,
            "json": json,
            "timeout": timeout,
        })
        if isinstance(self.payload, list):
            payload = self.payload[len(self.calls) - 1]
        else:
            payload = self.payload
        return DummyResponse(payload)


class TestMiniMaxSpeechService:
    def test_synthesize_returns_data_url(self):
        session = DummySession({
            "data": {
                "audio": "01020304",
                "status": 2,
            },
            "extra_info": {
                "audio_length": 320,
            },
            "trace_id": "trace-123",
            "base_resp": {
                "status_code": 0,
                "status_msg": "success",
            },
        })
        service = MiniMaxSpeechService(
            api_key="token",
            session=session,
            base_url="https://api.minimaxi.com/v1",
            model="speech-2.8-turbo",
            voice_id="male-qn-qingse",
        )

        result = service.synthesize("hello world", {"mood": "playful", "rate": 1.1})

        assert result["provider"] == "minimax_speech"
        assert result["mime_type"] == "audio/mpeg"
        assert result["audio_data_url"].startswith("data:audio/mpeg;base64,")
        assert result["trace_id"] == "trace-123"
        assert session.calls[0]["url"].endswith("/t2a_v2")
        assert session.calls[0]["json"]["voice_setting"]["emotion"] == "happy"
        assert session.calls[0]["json"]["subtitle_enable"] is True
        assert result["extra_info"]["resolved_model"] == "speech-2.8-turbo"

    def test_synthesize_falls_back_when_model_is_not_supported_by_plan(self):
        session = DummySession([
            {
                "data": {
                    "audio": "",
                    "status": 2,
                },
                "trace_id": "trace-fail",
                "base_resp": {
                    "status_code": 1004,
                    "status_msg": "your current token plan not support model, speech-2.8-turbo",
                },
            },
            {
                "data": {
                    "audio": "01020304",
                    "status": 2,
                },
                "extra_info": {
                    "audio_length": 180,
                },
                "trace_id": "trace-ok",
                "base_resp": {
                    "status_code": 0,
                    "status_msg": "success",
                },
            },
        ])
        service = MiniMaxSpeechService(
            api_key="token",
            session=session,
            base_url="https://api.minimaxi.com/v1",
            model="speech-2.8-turbo",
            voice_id="male-qn-qingse",
        )

        result = service.synthesize("hello world", {"mood": "calm"})

        assert len(session.calls) == 2
        assert session.calls[0]["json"]["model"] == "speech-2.8-turbo"
        assert session.calls[1]["json"]["model"] == "speech-2.8-hd"
        assert result["extra_info"]["resolved_model"] == "speech-2.8-hd"

    def test_get_provider_meta_reflects_configuration(self):
        service = MiniMaxSpeechService(api_key="token")

        meta = service.get_provider_meta()

        assert meta["provider"] == "minimax_speech"
        assert meta["configured"] is True
