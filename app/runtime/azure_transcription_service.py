"""Azure Speech STT proxy helpers."""

from __future__ import annotations

import base64
import tempfile
from pathlib import Path
from typing import Any

from app.config import AZURE_SPEECH_KEY, AZURE_SPEECH_REGION


class AzureTranscriptionError(Exception):
    """Raised when Azure speech recognition fails."""


class AzureTranscriptionService:
    """Call Azure Speech SDK and normalize the response for frontend transcription."""

    def __init__(
        self,
        speech_key: str | None = None,
        speech_region: str | None = None,
        speechsdk_module: Any | None = None,
    ) -> None:
        self.speech_key = speech_key or AZURE_SPEECH_KEY
        self.speech_region = speech_region or AZURE_SPEECH_REGION
        self._speechsdk = speechsdk_module

    def is_configured(self) -> bool:
        return bool(self.speech_key and self.speech_region and self._load_speechsdk() is not None)

    def get_provider_meta(self) -> dict[str, Any]:
        return {
            "provider": "azure_transcription",
            "configured": self.is_configured(),
            "region": self.speech_region,
            "sdk_available": self._load_speechsdk() is not None,
        }

    def transcribe(
        self,
        audio_base64: str,
        audio_format: str = "wav",
        language: str = "zh-CN",
        sample_rate: int = 16000,
    ) -> dict[str, Any]:
        if not self.speech_key or not self.speech_region:
            raise AzureTranscriptionError("Azure speech is not configured")
        if not audio_base64:
            raise AzureTranscriptionError("Azure transcription requires audio data")

        speechsdk = self._load_speechsdk()
        if speechsdk is None:
            raise AzureTranscriptionError("Azure Speech SDK is not installed")

        try:
            audio_bytes = base64.b64decode(audio_base64)
        except Exception as exc:  # noqa: BLE001
            raise AzureTranscriptionError("Azure transcription received invalid audio payload") from exc

        suffix = ".wav" if str(audio_format or "wav").lower() == "wav" else f".{audio_format.lower()}"
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
                handle.write(audio_bytes)
                temp_path = Path(handle.name)

            speech_config = speechsdk.SpeechConfig(
                subscription=self.speech_key,
                region=self.speech_region,
            )
            speech_config.speech_recognition_language = language or "zh-CN"

            audio_config = speechsdk.audio.AudioConfig(filename=str(temp_path))
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=speech_config,
                audio_config=audio_config,
            )
            result = recognizer.recognize_once_async().get()

            recognized_reason = getattr(speechsdk.ResultReason, "RecognizedSpeech", None)
            no_match_reason = getattr(speechsdk.ResultReason, "NoMatch", None)
            canceled_reason = getattr(speechsdk.ResultReason, "Canceled", None)
            result_reason = getattr(result, "reason", None)

            if canceled_reason is not None and result_reason == canceled_reason:
                cancellation = speechsdk.CancellationDetails.from_result(result)
                raise AzureTranscriptionError(
                    getattr(cancellation, "error_details", "")
                    or getattr(cancellation, "reason", "")
                    or "Azure transcription canceled"
                )

            if no_match_reason is not None and result_reason == no_match_reason:
                no_match = speechsdk.NoMatchDetails.from_result(result)
                return {
                    "provider": "azure_transcription",
                    "text": "",
                    "trace_id": getattr(result, "result_id", "") or "",
                    "status_code": "NoMatch",
                    "audio_info": {
                        "format": audio_format,
                        "sample_rate": sample_rate,
                        "language": language,
                    },
                    "utterances": [],
                    "extra_info": {
                        "reason": str(getattr(no_match, "reason", "") or "NoMatch"),
                    },
                }

            if recognized_reason is not None and result_reason != recognized_reason:
                raise AzureTranscriptionError("Azure transcription did not complete successfully")

            text = str(getattr(result, "text", "") or "").strip()
            return {
                "provider": "azure_transcription",
                "text": text,
                "trace_id": getattr(result, "result_id", "") or "",
                "status_code": "RecognizedSpeech" if text else "EmptyResult",
                "audio_info": {
                    "format": audio_format,
                    "sample_rate": sample_rate,
                    "language": language,
                },
                "utterances": ([{"text": text}] if text else []),
                "extra_info": {},
            }
        finally:
            if temp_path and temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass

    def _load_speechsdk(self):
        if self._speechsdk is not None:
            return self._speechsdk
        try:
            import azure.cognitiveservices.speech as speechsdk  # type: ignore
        except ImportError:
            return None
        self._speechsdk = speechsdk
        return speechsdk
