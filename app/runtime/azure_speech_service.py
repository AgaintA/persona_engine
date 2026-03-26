"""Azure Speech TTS proxy helpers."""

from __future__ import annotations

import base64
from datetime import timedelta
import html
import json
from typing import Any

from app.config import (
    AZURE_SPEECH_FORMAT,
    AZURE_SPEECH_KEY,
    AZURE_SPEECH_REGION,
    AZURE_SPEECH_VOICE_NAME,
)


class AzureSpeechError(Exception):
    """Raised when Azure speech synthesis fails."""


class AzureSpeechService:
    """Call Azure Speech SDK and normalize the response for frontend playback."""

    BLEND_SHAPE_INDEX = {
        "eyeBlinkLeft": 0,
        "eyeBlinkRight": 7,
        "jawOpen": 17,
        "mouthClose": 18,
        "mouthFunnel": 19,
        "mouthPucker": 20,
        "mouthSmileLeft": 23,
        "mouthSmileRight": 24,
        "mouthFrownLeft": 25,
        "mouthFrownRight": 26,
        "mouthStretchLeft": 29,
        "mouthStretchRight": 30,
        "mouthPressLeft": 35,
        "mouthPressRight": 36,
        "mouthLowerDownLeft": 37,
        "mouthLowerDownRight": 38,
        "mouthUpperUpLeft": 39,
        "mouthUpperUpRight": 40,
        "browDownLeft": 41,
        "browDownRight": 42,
        "browInnerUp": 43,
        "browOuterUpLeft": 44,
        "browOuterUpRight": 45,
        "cheekPuff": 46,
        "cheekSquintLeft": 47,
        "cheekSquintRight": 48,
    }

    def __init__(
        self,
        speech_key: str | None = None,
        speech_region: str | None = None,
        voice_name: str | None = None,
        audio_format: str | None = None,
        speechsdk_module: Any | None = None,
    ) -> None:
        self.speech_key = speech_key or AZURE_SPEECH_KEY
        self.speech_region = speech_region or AZURE_SPEECH_REGION
        self.voice_name = voice_name or AZURE_SPEECH_VOICE_NAME
        self.audio_format = audio_format or AZURE_SPEECH_FORMAT
        self._speechsdk = speechsdk_module

    def is_configured(self) -> bool:
        return bool(self.speech_key and self.speech_region and self._load_speechsdk() is not None)

    def get_provider_meta(self) -> dict[str, Any]:
        return {
            "provider": "azure_speech",
            "configured": self.is_configured(),
            "region": self.speech_region,
            "voice_name": self.voice_name,
            "audio_format": self.audio_format,
            "sdk_available": self._load_speechsdk() is not None,
        }

    def synthesize(self, text: str, voice_hint: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.speech_key or not self.speech_region:
            raise AzureSpeechError("Azure speech is not configured")

        speechsdk = self._load_speechsdk()
        if speechsdk is None:
            raise AzureSpeechError("Azure Speech SDK is not installed")

        normalized_hint = voice_hint or {}
        words: list[dict[str, Any]] = []
        viseme_events: list[dict[str, Any]] = []

        speech_config = speechsdk.SpeechConfig(
            subscription=self.speech_key,
            region=self.speech_region,
        )
        speech_config.speech_synthesis_voice_name = normalized_hint.get("voice_name") or self.voice_name
        speech_config.set_speech_synthesis_output_format(
            self._resolve_output_format(speechsdk, self.audio_format),
        )
        self._enable_event_properties(speechsdk, speech_config)

        synthesizer = speechsdk.SpeechSynthesizer(
            speech_config=speech_config,
            audio_config=None,
        )
        synthesizer.synthesis_word_boundary.connect(
            lambda evt: words.append(self._build_word_boundary(evt)),
        )
        synthesizer.viseme_received.connect(
            lambda evt: viseme_events.append(self._build_viseme_event(evt)),
        )

        result = synthesizer.speak_ssml_async(
            self._build_ssml(text, speech_config.speech_synthesis_voice_name, normalized_hint),
        ).get()

        success_reason = getattr(speechsdk.ResultReason, "SynthesizingAudioCompleted", None)
        canceled_reason = getattr(speechsdk.ResultReason, "Canceled", None)
        if getattr(result, "reason", None) == canceled_reason:
            cancellation = speechsdk.CancellationDetails.from_result(result)
            raise AzureSpeechError(
                getattr(cancellation, "error_details", "")
                or getattr(cancellation, "reason", "")
                or "Azure speech synthesis canceled"
            )
        if success_reason is not None and getattr(result, "reason", None) != success_reason:
            raise AzureSpeechError("Azure speech synthesis did not complete successfully")

        audio_data = bytes(getattr(result, "audio_data", b"") or b"")
        if not audio_data:
            raise AzureSpeechError("Azure speech response did not include audio data")

        audio_b64 = base64.b64encode(audio_data).decode("ascii")
        mime_type = self._resolve_mime_type(self.audio_format)
        audio_duration_ms = self._ticks_to_ms(getattr(result, "audio_duration", 0))
        viseme_timeline = self._build_viseme_timeline(viseme_events, audio_duration_ms)
        blend_shape_timeline = self._build_blend_shape_timeline(viseme_events)
        audio_duration_ms = max(
            audio_duration_ms,
            max((item.get("end_time", 0) for item in words), default=0),
            max((item.get("end_time", 0) for item in viseme_timeline), default=0),
            max((item.get("end_time", 0) for item in blend_shape_timeline), default=0),
        )
        return {
            "provider": "azure_speech",
            "format": self.audio_format,
            "mime_type": mime_type,
            "audio_base64": audio_b64,
            "audio_data_url": f"data:{mime_type};base64,{audio_b64}",
            "trace_id": getattr(result, "result_id", "") or "",
            "extra_info": {
                "transport": "azure_sdk",
                "audio_duration_ms": audio_duration_ms,
                "words": words,
                "subtitles": words,
                "visemes": viseme_events,
                "viseme_timeline": viseme_timeline,
                "blend_shape_timeline": blend_shape_timeline,
            },
        }

    def _load_speechsdk(self):
        if self._speechsdk is not None:
            return self._speechsdk
        try:
            import azure.cognitiveservices.speech as speechsdk  # type: ignore
        except ImportError:
            return None
        self._speechsdk = speechsdk
        return speechsdk

    @staticmethod
    def _resolve_output_format(speechsdk, audio_format: str):
        formats = getattr(speechsdk, "SpeechSynthesisOutputFormat")
        if str(audio_format or "mp3").lower() == "wav":
            return getattr(formats, "Riff24Khz16BitMonoPcm")
        return getattr(formats, "Audio24Khz48KBitRateMonoMp3")

    @staticmethod
    def _enable_event_properties(speechsdk, speech_config) -> None:
        property_ids = getattr(speechsdk, "PropertyId", None)
        if property_ids is None:
            return
        for property_name in (
            "SpeechServiceResponse_RequestWordBoundary",
            "SpeechServiceResponse_RequestSentenceBoundary",
            "SpeechServiceResponse_RequestViseme",
        ):
            property_id = getattr(property_ids, property_name, None)
            if property_id is not None:
                speech_config.set_property(property_id, "true")

    @staticmethod
    def _build_word_boundary(evt) -> dict[str, Any]:
        start_ms = AzureSpeechService._ticks_to_ms(getattr(evt, "audio_offset", 0))
        duration_ms = AzureSpeechService._ticks_to_ms(getattr(evt, "duration", 0))
        return {
            "text": getattr(evt, "text", "") or "",
            "start_time": start_ms,
            "end_time": start_ms + duration_ms,
            "duration_ms": duration_ms,
            "text_offset": getattr(evt, "text_offset", 0),
            "word_length": getattr(evt, "word_length", 0),
            "boundary_type": str(getattr(evt, "boundary_type", "")),
        }

    @staticmethod
    def _build_viseme_event(evt) -> dict[str, Any]:
        viseme_id = int(getattr(evt, "viseme_id", 0) or 0)
        preset = AzureSpeechService._resolve_viseme_preset(viseme_id)
        animation = getattr(evt, "animation", "") or ""
        parsed_animation = AzureSpeechService._parse_blend_shape_animation(animation)
        return {
            "viseme_id": viseme_id,
            "viseme_label": preset["label"],
            "mouth_open": preset["mouth_open"],
            "mouth_form": preset["mouth_form"],
            "audio_offset_ms": AzureSpeechService._ticks_to_ms(getattr(evt, "audio_offset", 0)),
            "animation": getattr(evt, "animation", "") or "",
            "animation_kind": "blend_shapes" if parsed_animation["frames"] else ("svg" if animation.strip().startswith("<svg") else ""),
            "blend_shape_frame_index": parsed_animation["frame_index"],
            "blend_shape_frames": parsed_animation["frames"],
        }

    @staticmethod
    def _build_viseme_timeline(viseme_events: list[dict[str, Any]], audio_duration_ms: int) -> list[dict[str, Any]]:
        if not viseme_events:
            return []

        sorted_events = sorted(
            (dict(event) for event in viseme_events),
            key=lambda item: (
                int(item.get("audio_offset_ms", 0) or 0),
                int(item.get("blend_shape_frame_index", 0) or 0),
            ),
        )
        timeline = []
        last_known_end = audio_duration_ms
        if last_known_end <= 0:
            for event in sorted_events:
                frame_index = int(event.get("blend_shape_frame_index", 0) or 0)
                frame_count = len(event.get("blend_shape_frames") or [])
                last_known_end = max(
                    last_known_end,
                    int(round((frame_index + frame_count) * (1000 / 60))),
                )
        for index, event in enumerate(sorted_events):
            frame_index = int(event.get("blend_shape_frame_index", 0) or 0)
            derived_start = int(round(frame_index * (1000 / 60))) if frame_index > 0 else 0
            start_time = int(event.get("audio_offset_ms", 0) or 0)
            if derived_start > 0:
                start_time = max(start_time, derived_start)
            if index < (len(sorted_events) - 1):
                next_event = sorted_events[index + 1]
                next_frame_index = int(next_event.get("blend_shape_frame_index", 0) or 0)
                next_start = int(next_event.get("audio_offset_ms", 0) or 0)
                if next_frame_index > 0:
                    next_start = max(next_start, int(round(next_frame_index * (1000 / 60))))
            else:
                next_start = max(last_known_end, start_time)
            end_time = max(start_time, next_start)
            timeline.append({
                **event,
                "start_time": start_time,
                "end_time": end_time,
                "duration_ms": max(0, end_time - start_time),
            })
        return timeline

    @classmethod
    def _build_blend_shape_timeline(cls, viseme_events: list[dict[str, Any]]) -> list[dict[str, Any]]:
        frame_step_ms = 1000 / 60
        timeline = []
        for event in sorted(viseme_events, key=lambda item: item.get("audio_offset_ms", 0)):
            start_time = int(event.get("audio_offset_ms", 0) or 0)
            frame_index_offset = int(event.get("blend_shape_frame_index", 0) or 0)
            if frame_index_offset > 0:
                start_time = max(start_time, int(round(frame_index_offset * frame_step_ms)))
            for frame_index, frame in enumerate(event.get("blend_shape_frames") or []):
                frame_start = int(round(start_time + (frame_index * frame_step_ms)))
                frame_end = int(round(frame_start + frame_step_ms))
                timeline.append({
                    **frame,
                    "viseme_id": event.get("viseme_id", 0),
                    "viseme_label": event.get("viseme_label", ""),
                    "start_time": frame_start,
                    "end_time": frame_end,
                })
        return timeline

    @staticmethod
    def _resolve_viseme_preset(viseme_id: int) -> dict[str, float | str]:
        presets = {
            0: {"label": "silence", "mouth_open": 0.02, "mouth_form": 0.0},
            1: {"label": "ae_eh", "mouth_open": 0.58, "mouth_form": 0.18},
            2: {"label": "aa", "mouth_open": 0.86, "mouth_form": 0.08},
            3: {"label": "ah", "mouth_open": 0.72, "mouth_form": 0.02},
            4: {"label": "ao", "mouth_open": 0.76, "mouth_form": -0.28},
            5: {"label": "er", "mouth_open": 0.34, "mouth_form": -0.12},
            6: {"label": "y_iy_ih_ix", "mouth_open": 0.28, "mouth_form": 0.42},
            7: {"label": "w_uw", "mouth_open": 0.32, "mouth_form": -0.56},
            8: {"label": "ow", "mouth_open": 0.42, "mouth_form": -0.38},
            9: {"label": "aw", "mouth_open": 0.74, "mouth_form": -0.12},
            10: {"label": "oy", "mouth_open": 0.52, "mouth_form": -0.16},
            11: {"label": "ay", "mouth_open": 0.66, "mouth_form": 0.1},
            12: {"label": "h", "mouth_open": 0.18, "mouth_form": 0.0},
            13: {"label": "r", "mouth_open": 0.24, "mouth_form": -0.08},
            14: {"label": "l", "mouth_open": 0.22, "mouth_form": 0.06},
            15: {"label": "s_z", "mouth_open": 0.16, "mouth_form": 0.46},
            16: {"label": "sh_ch_jh_zh", "mouth_open": 0.22, "mouth_form": 0.22},
            17: {"label": "th_dh", "mouth_open": 0.26, "mouth_form": 0.04},
            18: {"label": "f_v", "mouth_open": 0.12, "mouth_form": -0.04},
            19: {"label": "d_t_n", "mouth_open": 0.16, "mouth_form": 0.02},
            20: {"label": "k_g_ng", "mouth_open": 0.18, "mouth_form": 0.0},
            21: {"label": "p_b_m", "mouth_open": 0.06, "mouth_form": -0.06},
        }
        return presets.get(viseme_id, {"label": f"viseme_{viseme_id}", "mouth_open": 0.22, "mouth_form": 0.0})

    @classmethod
    def _parse_blend_shape_animation(cls, animation: str) -> dict[str, Any]:
        if not animation:
            return {"frame_index": 0, "frames": []}
        try:
            payload = json.loads(animation)
        except json.JSONDecodeError:
            return {"frame_index": 0, "frames": []}

        blend_shapes = payload.get("BlendShapes") if isinstance(payload, dict) else None
        if not isinstance(blend_shapes, list):
            return {"frame_index": 0, "frames": []}

        return {
            "frame_index": int(payload.get("FrameIndex", 0) or 0) if isinstance(payload, dict) else 0,
            "frames": [cls._summarize_blend_frame(frame) for frame in blend_shapes if isinstance(frame, list)],
        }

    @classmethod
    def _summarize_blend_frame(cls, frame: list[Any]) -> dict[str, Any]:
        def value(name: str) -> float:
            index = cls.BLEND_SHAPE_INDEX[name]
            try:
                return max(0.0, min(float(frame[index]), 1.0))
            except (IndexError, TypeError, ValueError):
                return 0.0

        jaw_open = value("jawOpen")
        mouth_close = value("mouthClose")
        mouth_funnel = value("mouthFunnel")
        mouth_pucker = value("mouthPucker")
        smile = (value("mouthSmileLeft") + value("mouthSmileRight")) * 0.5
        frown = (value("mouthFrownLeft") + value("mouthFrownRight")) * 0.5
        stretch = (value("mouthStretchLeft") + value("mouthStretchRight")) * 0.5
        press = (value("mouthPressLeft") + value("mouthPressRight")) * 0.5
        upper = (value("mouthUpperUpLeft") + value("mouthUpperUpRight")) * 0.5
        lower = (value("mouthLowerDownLeft") + value("mouthLowerDownRight")) * 0.5
        blink = (value("eyeBlinkLeft") + value("eyeBlinkRight")) * 0.5
        brow_up = (value("browInnerUp") + value("browOuterUpLeft") + value("browOuterUpRight")) / 3
        brow_down = (value("browDownLeft") + value("browDownRight")) * 0.5
        cheek = (value("cheekPuff") + value("cheekSquintLeft") + value("cheekSquintRight")) / 3

        mouth_open = max(0.0, min((jaw_open * 0.76) + (lower * 0.16) + (upper * 0.08) - (mouth_close * 0.45) - (press * 0.12), 1.0))
        mouth_form = max(-1.0, min((stretch * 0.42) + (smile * 0.34) - (mouth_funnel * 0.38) - (mouth_pucker * 0.46) - (frown * 0.18), 1.0))
        expression_bias = max(-1.0, min((smile * 0.58) + (brow_up * 0.16) + (cheek * 0.12) - (frown * 0.46) - (brow_down * 0.18), 1.0))
        brow_expression = max(-1.0, min((brow_up * 0.72) - (brow_down * 0.68), 1.0))

        return {
            "mouth_open": mouth_open,
            "mouth_form": mouth_form,
            "blink": blink,
            "smile": smile,
            "frown": frown,
            "brow_up": brow_up,
            "brow_down": brow_down,
            "brow_expression": brow_expression,
            "expression_bias": expression_bias,
        }

    @staticmethod
    def _ticks_to_ms(value: Any) -> int:
        if isinstance(value, timedelta):
            return max(0, int(round(value.total_seconds() * 1000)))
        try:
            return max(0, int(round(int(value or 0) / 10000)))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _build_ssml(text: str, voice_name: str, voice_hint: dict[str, Any]) -> str:
        lang = str(voice_hint.get("lang") or "zh-CN")
        escaped_text = html.escape(text or "")
        rate = max(0.1, min(float(voice_hint.get("rate", 1.0)), 2.0))
        pitch = max(0.5, min(float(voice_hint.get("pitch", 1.0)), 2.0))
        volume = max(0.1, min(float(voice_hint.get("volume", 1.0)), 2.0))
        pitch_percent = int(round((pitch - 1.0) * 100))
        volume_percent = int(round((volume - 1.0) * 100))

        return (
            "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' "
            "xmlns:mstts='http://www.w3.org/2001/mstts' "
            f"xml:lang='{lang}'>"
            f"<voice name='{html.escape(voice_name)}'>"
            "<mstts:viseme type='FacialExpression'/>"
            f"<prosody rate='{int(round(rate * 100))}%' pitch='{pitch_percent:+d}%' volume='{volume_percent:+d}%'>"
            f"{escaped_text}"
            "</prosody>"
            "</voice>"
            "</speak>"
        )

    @staticmethod
    def _resolve_mime_type(audio_format: str) -> str:
        if str(audio_format or "mp3").lower() == "wav":
            return "audio/wav"
        return "audio/mpeg"
