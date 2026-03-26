"""Azure transcription service tests."""

from app.runtime.azure_transcription_service import AzureTranscriptionError, AzureTranscriptionService


class _FakeAsyncResult:
    def __init__(self, result):
        self._result = result

    def get(self):
        return self._result


class _FakeRecognitionResult:
    def __init__(self, reason, text="你好", result_id="azure-trace"):
        self.reason = reason
        self.text = text
        self.result_id = result_id


class _FakeRecognizer:
    def __init__(self, result):
        self._result = result

    def recognize_once_async(self):
        return _FakeAsyncResult(self._result)


class _FakeAudioConfig:
    def __init__(self, filename):
        self.filename = filename


class _FakeSpeechConfig:
    def __init__(self, subscription, region):
        self.subscription = subscription
        self.region = region
        self.speech_recognition_language = ""


class _FakeCancellationDetails:
    @staticmethod
    def from_result(_result):
        class _Details:
            error_details = "canceled"
            reason = "Canceled"

        return _Details()


class _FakeNoMatchDetails:
    @staticmethod
    def from_result(_result):
        class _Details:
            reason = "NotRecognized"

        return _Details()


class _FakeSpeechSDK:
    class ResultReason:
        RecognizedSpeech = "RecognizedSpeech"
        NoMatch = "NoMatch"
        Canceled = "Canceled"

    class audio:
        AudioConfig = _FakeAudioConfig

    SpeechConfig = _FakeSpeechConfig
    CancellationDetails = _FakeCancellationDetails
    NoMatchDetails = _FakeNoMatchDetails

    def __init__(self, result):
        self._result = result

    def SpeechRecognizer(self, speech_config, audio_config):  # noqa: N802
        assert speech_config.subscription
        assert speech_config.region
        assert audio_config.filename
        return _FakeRecognizer(self._result)


class TestAzureTranscriptionService:
    def test_transcribe_returns_recognized_text(self):
        sdk = _FakeSpeechSDK(_FakeRecognitionResult(reason=_FakeSpeechSDK.ResultReason.RecognizedSpeech))
        service = AzureTranscriptionService(
            speech_key="key",
            speech_region="eastasia",
            speechsdk_module=sdk,
        )

        payload = service.transcribe("UklGRiQAAABXQVZF", audio_format="wav", language="zh-CN", sample_rate=16000)

        assert payload["provider"] == "azure_transcription"
        assert payload["text"] == "你好"
        assert payload["status_code"] == "RecognizedSpeech"
        assert payload["trace_id"] == "azure-trace"

    def test_transcribe_returns_empty_for_no_match(self):
        sdk = _FakeSpeechSDK(_FakeRecognitionResult(reason=_FakeSpeechSDK.ResultReason.NoMatch, text=""))
        service = AzureTranscriptionService(
            speech_key="key",
            speech_region="eastasia",
            speechsdk_module=sdk,
        )

        payload = service.transcribe("UklGRiQAAABXQVZF", audio_format="wav", language="zh-CN", sample_rate=16000)

        assert payload["text"] == ""
        assert payload["status_code"] == "NoMatch"

    def test_transcribe_raises_for_canceled_result(self):
        sdk = _FakeSpeechSDK(_FakeRecognitionResult(reason=_FakeSpeechSDK.ResultReason.Canceled, text=""))
        service = AzureTranscriptionService(
            speech_key="key",
            speech_region="eastasia",
            speechsdk_module=sdk,
        )

        try:
            service.transcribe("UklGRiQAAABXQVZF", audio_format="wav", language="zh-CN", sample_rate=16000)
        except AzureTranscriptionError as exc:
            assert "canceled" in str(exc).lower()
        else:
            raise AssertionError("Expected AzureTranscriptionError for canceled recognition")
