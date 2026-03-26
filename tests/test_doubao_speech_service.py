"""Doubao speech service tests."""

from app.runtime import DoubaoSpeechService


class DummyResponse:
    def __init__(self, payload=None, lines=None, headers=None):
        self._payload = payload
        self._lines = lines or []
        self.headers = headers or {}
        self.status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload

    def iter_lines(self, decode_unicode=False):
        for line in self._lines:
            yield line


class DummySession:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []
        self.headers = {}

    def post(self, url, json, timeout, headers=None, stream=False):
        self.calls.append({
            "url": url,
            "json": json,
            "timeout": timeout,
            "headers": headers or {},
            "stream": stream,
        })
        if isinstance(self.payload, dict) and "lines" in self.payload:
            return DummyResponse(lines=self.payload["lines"], headers=self.payload.get("headers"))
        return DummyResponse(self.payload)


class TestDoubaoSpeechService:
    def test_synthesize_prefers_v3_stream_and_collects_subtitles(self):
        session = DummySession({
            "headers": {
                "X-Tt-Logid": "stream-logid-123",
            },
            "lines": [
                '{"code":0,"message":"","data":"QUJD"}',
                '{"code":0,"message":"","data":null,"sentence":{"text":"音频文件能够正常播放。","words":[{"text":"音频","startTime":0.0,"endTime":0.4,"phonemes":[{"ph":"yin"}]},{"text":"文件","startTime":0.4,"endTime":0.8,"phonemes":[{"ph":"wen"}]}],"phonemes":[]}}',
                '{"code":20000000,"message":"OK","data":null,"usage":{"text_words":8}}',
            ],
        })
        service = DoubaoSpeechService(
            api_key="api-key",
            session=session,
            base_url="https://openspeech.bytedance.com",
            cluster="volcano_tts",
            voice_id="BV001_streaming",
            stream_enabled=True,
        )

        result = service.synthesize("hello world", {"rate": 1.1})

        assert result["provider"] == "doubao_speech"
        assert result["trace_id"] == "stream-logid-123"
        assert result["audio_data_url"].startswith("data:audio/mpeg;base64,")
        assert result["extra_info"]["transport"] == "http_v3_stream"
        assert result["extra_info"]["subtitles"][0]["text"] == "音频"
        assert result["extra_info"]["sentences"][0]["text"] == "音频文件能够正常播放。"
        assert session.calls[0]["url"].endswith("/api/v3/tts/unidirectional")
        assert session.calls[0]["headers"]["X-Api-Resource-Id"] == "volc.service_type.10029"
        assert session.calls[0]["headers"]["x-api-key"] == "api-key"

    def test_synthesize_returns_data_url(self):
        session = DummySession({
            "reqid": "req-123",
            "code": 3000,
            "message": "success",
            "sequence": -1,
            "data": "QUJDRA==",
            "addition": {
                "duration": "320",
            },
        })
        service = DoubaoSpeechService(
            app_id="appid",
            token="token",
            session=session,
            base_url="https://openspeech.bytedance.com",
            cluster="volcano_tts",
            voice_id="BV001_streaming",
            stream_enabled=False,
        )

        result = service.synthesize("hello world", {"rate": 1.1})

        assert result["provider"] == "doubao_speech"
        assert result["mime_type"] == "audio/mpeg"
        assert result["audio_data_url"].startswith("data:audio/mpeg;base64,")
        assert result["trace_id"] == "req-123"
        assert session.calls[0]["url"].endswith("/api/v1/tts")
        assert session.calls[0]["json"]["app"]["cluster"] == "volcano_tts"
        assert session.calls[0]["json"]["audio"]["voice_type"] == "BV001_streaming"
        assert result["extra_info"]["transport"] == "http_v1"

    def test_synthesize_falls_back_to_v1_when_stream_fails(self):
        class StreamFailSession(DummySession):
            def __init__(self):
                super().__init__({
                    "reqid": "req-123",
                    "code": 3000,
                    "message": "success",
                    "sequence": -1,
                    "data": "QUJDRA==",
                    "addition": {
                        "duration": "320",
                    },
                })
                self.stream_failed = False

            def post(self, url, json, timeout, headers=None, stream=False):
                self.calls.append({
                    "url": url,
                    "json": json,
                    "timeout": timeout,
                    "headers": headers or {},
                    "stream": stream,
                })
                if url.endswith("/api/v3/tts/unidirectional/sse") and not self.stream_failed:
                    self.stream_failed = True
                    raise RuntimeError("stream_unavailable")
                if url.endswith("/api/v3/tts/unidirectional") and not self.stream_failed:
                    self.stream_failed = True
                    raise RuntimeError("stream_unavailable")
                return DummyResponse(self.payload)

        session = StreamFailSession()
        service = DoubaoSpeechService(
            api_key="api-key",
            session=session,
            base_url="https://openspeech.bytedance.com",
            cluster="volcano_tts",
            voice_id="BV001_streaming",
            stream_enabled=True,
        )

        result = service.synthesize("hello world", {"rate": 1.1})

        assert len(session.calls) == 2
        assert session.calls[0]["url"].endswith("/api/v3/tts/unidirectional")
        assert session.calls[1]["url"].endswith("/api/v1/tts")
        assert result["extra_info"]["transport"] == "http_v1"

    def test_get_provider_meta_reflects_configuration(self):
        service = DoubaoSpeechService(api_key="api-key")

        meta = service.get_provider_meta()

        assert meta["provider"] == "doubao_speech"
        assert meta["configured"] is True
        assert meta["stream_enabled"] is True
        assert meta["auth_mode"] == "x-api-key"
