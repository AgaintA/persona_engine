"""Azure speech service tests."""

from datetime import timedelta

from app.runtime import AzureSpeechService


class EventSignal:
    def __init__(self):
        self.handlers = []

    def connect(self, handler):
        self.handlers.append(handler)

    def emit(self, event):
        for handler in self.handlers:
            handler(event)


class FakeSpeechConfig:
    def __init__(self, subscription, region):
        self.subscription = subscription
        self.region = region
        self.speech_synthesis_voice_name = ""
        self.properties = {}
        self.output_format = None

    def set_speech_synthesis_output_format(self, value):
        self.output_format = value

    def set_property(self, property_id, value):
        self.properties[property_id] = value


class FakeSpeechSynthesizer:
    def __init__(self, speech_config, audio_config=None):
        self.speech_config = speech_config
        self.audio_config = audio_config
        self.synthesis_word_boundary = EventSignal()
        self.viseme_received = EventSignal()

    def speak_ssml_async(self, _ssml):
        synthesizer = self

        class Task:
            def get(self_inner):
                synthesizer.synthesis_word_boundary.emit(type("Evt", (), {
                    "audio_offset": 0,
                    "duration": 2_500_000,
                    "text": "浣犲ソ",
                    "text_offset": 0,
                    "word_length": 2,
                    "boundary_type": "Word",
                })())
                synthesizer.synthesis_word_boundary.emit(type("Evt", (), {
                    "audio_offset": 2_500_000,
                    "duration": 3_000_000,
                    "text": "涓栫晫",
                    "text_offset": 2,
                    "word_length": 2,
                    "boundary_type": "Word",
                })())
                synthesizer.viseme_received.emit(type("Evt", (), {
                    "audio_offset": 1_000_000,
                    "viseme_id": 9,
                    "animation": '{"FrameIndex":0,"BlendShapes":[[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.6,0.1,0.2,0.1,0,0,0.35,0.3,0.05,0.02,0,0,0.22,0.22,0,0,0,0,0.05,0.05,0.12,0.12,0.08,0.08,0.01,0.01,0.02,0.02,0.02,0.02,0.03,0.03,0,0,0,0,0,0],[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.7,0.08,0.18,0.08,0,0,0.42,0.36,0.03,0.01,0,0,0.24,0.24,0,0,0,0,0.04,0.04,0.11,0.11,0.08,0.08,0.01,0.01,0.02,0.02,0.02,0.02,0.03,0.03,0,0,0,0,0,0]]}',
                })())
                return type("Result", (), {
                    "reason": FakeSpeechSdk.ResultReason.SynthesizingAudioCompleted,
                    "audio_data": b"\x01\x02\x03\x04",
                    "audio_duration": 5_500_000,
                    "result_id": "azure-trace-123",
                })()

        return Task()


class FakeCancellationDetails:
    @staticmethod
    def from_result(_result):
        return type("Cancellation", (), {
            "reason": "Error",
            "error_details": "synthesis canceled",
        })()


class FakeSpeechSdk:
    SpeechConfig = FakeSpeechConfig
    SpeechSynthesizer = FakeSpeechSynthesizer
    CancellationDetails = FakeCancellationDetails

    class SpeechSynthesisOutputFormat:
        Audio24Khz48KBitRateMonoMp3 = "mp3-format"
        Riff24Khz16BitMonoPcm = "wav-format"

    class PropertyId:
        SpeechServiceResponse_RequestWordBoundary = "word-boundary"
        SpeechServiceResponse_RequestSentenceBoundary = "sentence-boundary"
        SpeechServiceResponse_RequestViseme = "viseme"

    class ResultReason:
        SynthesizingAudioCompleted = "completed"
        Canceled = "canceled"


class TestAzureSpeechService:
    def test_synthesize_returns_audio_and_word_markers(self):
        service = AzureSpeechService(
            speech_key="key",
            speech_region="eastasia",
            speechsdk_module=FakeSpeechSdk,
        )

        result = service.synthesize("浣犲ソ涓栫晫", {"rate": 1.05})

        assert result["provider"] == "azure_speech"
        assert result["mime_type"] == "audio/mpeg"
        assert result["trace_id"] == "azure-trace-123"
        assert result["audio_data_url"].startswith("data:audio/mpeg;base64,")
        assert result["extra_info"]["transport"] == "azure_sdk"
        assert result["extra_info"]["words"][0]["text"] == "浣犲ソ"
        assert result["extra_info"]["subtitles"][1]["text"] == "涓栫晫"
        assert result["extra_info"]["visemes"][0]["viseme_id"] == 9
        assert result["extra_info"]["visemes"][0]["viseme_label"] == "aw"
        assert result["extra_info"]["visemes"][0]["animation_kind"] == "blend_shapes"
        assert len(result["extra_info"]["visemes"][0]["blend_shape_frames"]) == 2
        assert result["extra_info"]["visemes"][0]["blend_shape_frames"][0]["brow_up"] >= 0
        assert result["extra_info"]["visemes"][0]["blend_shape_frames"][0]["brow_expression"] <= 1
        assert result["extra_info"]["viseme_timeline"][0]["start_time"] == 100
        assert result["extra_info"]["viseme_timeline"][0]["end_time"] == 550
        assert result["extra_info"]["blend_shape_timeline"][0]["start_time"] == 100
        assert result["extra_info"]["blend_shape_timeline"][0]["mouth_open"] > 0.4

    def test_supports_timedelta_audio_duration(self):
        service = AzureSpeechService(
            speech_key="key",
            speech_region="eastasia",
            speechsdk_module=FakeSpeechSdk,
        )

        assert service._ticks_to_ms(timedelta(milliseconds=381)) == 381

    def test_builds_timeline_from_frame_index_when_viseme_offsets_are_zero(self):
        service = AzureSpeechService(
            speech_key="key",
            speech_region="eastasia",
            speechsdk_module=FakeSpeechSdk,
        )
        viseme_events = [
            {
                "viseme_id": 0,
                "viseme_label": "silence",
                "mouth_open": 0.02,
                "mouth_form": 0.0,
                "audio_offset_ms": 0,
                "blend_shape_frame_index": 0,
                "blend_shape_frames": [{"mouth_open": 0.15, "mouth_form": -0.04}],
            },
            {
                "viseme_id": 4,
                "viseme_label": "ao",
                "mouth_open": 0.76,
                "mouth_form": -0.28,
                "audio_offset_ms": 0,
                "blend_shape_frame_index": 7,
                "blend_shape_frames": [{"mouth_open": 0.42, "mouth_form": -0.15}] * 4,
            },
            {
                "viseme_id": 6,
                "viseme_label": "y_iy_ih_ix",
                "mouth_open": 0.28,
                "mouth_form": 0.42,
                "audio_offset_ms": 0,
                "blend_shape_frame_index": 11,
                "blend_shape_frames": [{"mouth_open": 0.3, "mouth_form": 0.18}] * 3,
            },
        ]

        viseme_timeline = service._build_viseme_timeline(viseme_events, audio_duration_ms=0)
        blend_timeline = service._build_blend_shape_timeline(viseme_events)

        assert viseme_timeline[0]["start_time"] == 0
        assert viseme_timeline[0]["end_time"] > 0
        assert viseme_timeline[1]["start_time"] >= 117
        assert viseme_timeline[2]["start_time"] >= 183
        assert blend_timeline[0]["start_time"] == 0
        assert blend_timeline[1]["start_time"] >= 117

    def test_get_provider_meta_reflects_configuration(self):
        service = AzureSpeechService(
            speech_key="key",
            speech_region="eastasia",
            speechsdk_module=FakeSpeechSdk,
        )

        meta = service.get_provider_meta()

        assert meta["provider"] == "azure_speech"
        assert meta["configured"] is True
        assert meta["sdk_available"] is True
