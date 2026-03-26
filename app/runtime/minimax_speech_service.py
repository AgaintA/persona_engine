"""MiniMax speech proxy helpers."""

from __future__ import annotations

import base64
from typing import Any

import requests

from app.config import (
    MINIMAX_SPEECH_API_KEY,
    MINIMAX_SPEECH_BASE_URL,
    MINIMAX_SPEECH_FORMAT,
    MINIMAX_SPEECH_MODEL,
    MINIMAX_SPEECH_SUBTITLE_ENABLE,
    MINIMAX_SPEECH_VOICE_ID,
)


class MiniMaxSpeechError(Exception):
    """Raised when MiniMax speech synthesis fails."""


class MiniMaxSpeechService:
    """Call MiniMax TTS and normalize the response for frontend playback."""

    FALLBACK_MODELS = (
        "speech-2.8-hd",
        "speech-2.6-hd",
        "speech-02-hd",
        "speech-01-hd",
    )

    MOOD_TO_EMOTION = {
        "playful": "happy",
        "engaged": "happy",
        "softened": "calm",
        "calm": "calm",
        "reflective": "calm",
        "guarded": "neutral",
        "heavy": "sad",
        "neutral": "neutral",
    }

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        voice_id: str | None = None,
        audio_format: str | None = None,
        subtitle_enable: bool | None = None,
        timeout: int = 30,
        session: requests.Session | None = None,
    ) -> None:
        self.api_key = api_key or MINIMAX_SPEECH_API_KEY
        self.base_url = (base_url or MINIMAX_SPEECH_BASE_URL).rstrip("/")
        self.model = model or MINIMAX_SPEECH_MODEL
        self.voice_id = voice_id or MINIMAX_SPEECH_VOICE_ID
        self.audio_format = audio_format or MINIMAX_SPEECH_FORMAT
        self.subtitle_enable = MINIMAX_SPEECH_SUBTITLE_ENABLE if subtitle_enable is None else subtitle_enable
        self.timeout = timeout
        self._session = session or requests.Session()
        self._session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        })

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def get_provider_meta(self) -> dict[str, Any]:
        return {
            "provider": "minimax_speech",
            "configured": self.is_configured(),
            "model": self.model,
            "voice_id": self.voice_id,
            "audio_format": self.audio_format,
            "subtitle_enable": self.subtitle_enable,
        }

    def synthesize(self, text: str, voice_hint: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.is_configured():
            raise MiniMaxSpeechError("MiniMax speech is not configured")

        preferred_model = self.model
        candidate_models = [preferred_model]
        candidate_models.extend(model for model in self.FALLBACK_MODELS if model != preferred_model)

        last_error: Exception | None = None
        for model_name in candidate_models:
            try:
                return self._synthesize_with_model(model_name, text, voice_hint or {})
            except MiniMaxSpeechError as exc:
                last_error = exc
                message = str(exc)
                if "token plan not support model" not in message:
                    raise

        raise last_error or MiniMaxSpeechError("MiniMax speech request failed")

    def _synthesize_with_model(self, model_name: str, text: str, voice_hint: dict[str, Any]) -> dict[str, Any]:
        payload = self._build_payload(model_name, text, voice_hint)
        response = self._session.post(
            f"{self.base_url}/t2a_v2",
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()

        data = response.json()
        base_resp = data.get("base_resp") or {}
        if base_resp.get("status_code") not in (0, None):
            raise MiniMaxSpeechError(base_resp.get("status_msg") or "MiniMax speech request failed")

        audio_hex = ((data.get("data") or {}).get("audio") or "").strip()
        if not audio_hex:
            raise MiniMaxSpeechError("MiniMax speech response did not include audio data")

        try:
            audio_bytes = bytes.fromhex(audio_hex)
        except ValueError as exc:
            raise MiniMaxSpeechError("MiniMax speech returned invalid audio payload") from exc

        audio_b64 = base64.b64encode(audio_bytes).decode("ascii")
        mime_type = self._resolve_mime_type(self.audio_format)
        extra_info = data.get("extra_info") or {}

        return {
            "provider": "minimax_speech",
            "format": self.audio_format,
            "mime_type": mime_type,
            "audio_base64": audio_b64,
            "audio_data_url": f"data:{mime_type};base64,{audio_b64}",
            "trace_id": data.get("trace_id", ""),
            "extra_info": {
                **extra_info,
                "resolved_model": model_name,
            },
        }

    def _build_payload(self, model_name: str, text: str, voice_hint: dict[str, Any]) -> dict[str, Any]:
        mood = str(voice_hint.get("mood") or "neutral")
        emotion = str(voice_hint.get("emotion") or self.MOOD_TO_EMOTION.get(mood, "neutral"))
        rate = max(0.5, min(float(voice_hint.get("rate", 1.0)), 2.0))
        volume = max(0.1, min(float(voice_hint.get("volume", 1.0)), 1.0))
        pitch = max(-12.0, min((float(voice_hint.get("pitch", 1.0)) - 1.0) * 12.0, 12.0))

        return {
            "model": model_name,
            "text": text,
            "stream": False,
            "voice_setting": {
                "voice_id": voice_hint.get("voice_id") or self.voice_id,
                "speed": int(round(rate)),
                "vol": int(round(volume)),
                "pitch": int(round(pitch)),
                "emotion": emotion,
            },
            "audio_setting": {
                "sample_rate": 32000,
                "bitrate": 128000,
                "format": self.audio_format,
                "channel": 1,
            },
            "output_format": "hex",
            "subtitle_enable": self.subtitle_enable,
        }

    @staticmethod
    def _resolve_mime_type(audio_format: str) -> str:
        normalized = str(audio_format or "mp3").lower()
        if normalized == "wav":
            return "audio/wav"
        if normalized == "flac":
            return "audio/flac"
        return "audio/mpeg"
