"""Doubao speech proxy helpers."""

from __future__ import annotations

import base64
import json
import uuid
from typing import Any

import requests

from app.config import (
    DOUBAO_SPEECH_APP_ID,
    DOUBAO_SPEECH_API_KEY,
    DOUBAO_SPEECH_BASE_URL,
    DOUBAO_SPEECH_CLUSTER,
    DOUBAO_SPEECH_ENABLE_SUBTITLE,
    DOUBAO_SPEECH_FORMAT,
    DOUBAO_SPEECH_RESOURCE_ID,
    DOUBAO_SPEECH_STREAM_ENABLE,
    DOUBAO_SPEECH_STREAM_MODEL,
    DOUBAO_SPEECH_TOKEN,
    DOUBAO_SPEECH_UID,
    DOUBAO_SPEECH_VOICE_ID,
)


class DoubaoSpeechError(Exception):
    """Raised when Doubao speech synthesis fails."""


class DoubaoSpeechService:
    """Call Doubao TTS and normalize the response for frontend playback."""

    def __init__(
        self,
        app_id: str | None = None,
        api_key: str | None = None,
        token: str | None = None,
        base_url: str | None = None,
        cluster: str | None = None,
        voice_id: str | None = None,
        audio_format: str | None = None,
        uid: str | None = None,
        stream_enabled: bool | None = None,
        resource_id: str | None = None,
        stream_model: str | None = None,
        enable_subtitle: bool | None = None,
        timeout: int = 30,
        session: requests.Session | None = None,
    ) -> None:
        self.app_id = app_id or DOUBAO_SPEECH_APP_ID
        self.api_key = api_key or DOUBAO_SPEECH_API_KEY or token or DOUBAO_SPEECH_TOKEN
        self.token = token or DOUBAO_SPEECH_TOKEN
        self.base_url = (base_url or DOUBAO_SPEECH_BASE_URL).rstrip("/")
        self.cluster = cluster or DOUBAO_SPEECH_CLUSTER
        self.voice_id = voice_id or DOUBAO_SPEECH_VOICE_ID
        self.audio_format = audio_format or DOUBAO_SPEECH_FORMAT
        self.uid = uid or DOUBAO_SPEECH_UID
        self.stream_enabled = DOUBAO_SPEECH_STREAM_ENABLE if stream_enabled is None else stream_enabled
        self.resource_id = resource_id or DOUBAO_SPEECH_RESOURCE_ID
        self.stream_model = stream_model or DOUBAO_SPEECH_STREAM_MODEL
        self.enable_subtitle = DOUBAO_SPEECH_ENABLE_SUBTITLE if enable_subtitle is None else enable_subtitle
        self.timeout = timeout
        self._session = session or requests.Session()
        self._session.headers.update({
            "Content-Type": "application/json",
        })

    def is_configured(self) -> bool:
        return bool(self.api_key or (self.app_id and self.token))

    def get_provider_meta(self) -> dict[str, Any]:
        return {
            "provider": "doubao_speech",
            "configured": self.is_configured(),
            "app_id": self.app_id,
            "auth_mode": "x-api-key" if self.api_key else "appid_token",
            "cluster": self.cluster,
            "voice_id": self.voice_id,
            "audio_format": self.audio_format,
            "stream_enabled": self.stream_enabled,
            "resource_id": self.resource_id,
            "stream_model": self.stream_model,
            "enable_subtitle": self.enable_subtitle,
        }

    def synthesize(self, text: str, voice_hint: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self.is_configured():
            raise DoubaoSpeechError("Doubao speech is not configured")

        normalized_hint = voice_hint or {}
        if self.stream_enabled:
            try:
                return self._synthesize_stream(text, normalized_hint)
            except Exception:
                return self._synthesize_v1(text, normalized_hint)

        return self._synthesize_v1(text, normalized_hint)

    def _synthesize_stream(self, text: str, voice_hint: dict[str, Any]) -> dict[str, Any]:
        headers = {
            "x-api-key": voice_hint.get("api_key") or self.api_key,
            "X-Api-Resource-Id": voice_hint.get("resource_id") or self.resource_id,
            "Connection": "keep-alive",
        }
        payload = self._build_stream_payload(text, voice_hint)
        response = self._session.post(
            f"{self.base_url}/api/v3/tts/unidirectional",
            headers=headers,
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()

        audio_chunks: list[bytes] = []
        subtitles: list[dict[str, Any]] = []
        sentences: list[dict[str, Any]] = []
        usage: dict[str, Any] = {}

        for raw_line in response.iter_lines(decode_unicode=True):
            if raw_line is None:
                continue
            line = raw_line.strip()
            if not line:
                continue

            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise DoubaoSpeechError("Doubao v3 stream returned invalid JSON line") from exc

            code = int(item.get("code", 0) or 0)
            if code == 0 and item.get("data"):
                audio_b64 = str(item.get("data") or "").strip()
                if audio_b64:
                    try:
                        audio_chunks.append(base64.b64decode(audio_b64))
                    except Exception as exc:
                        raise DoubaoSpeechError("Doubao v3 returned invalid audio chunk") from exc

            if code == 0 and item.get("sentence"):
                sentence = item.get("sentence") or {}
                if sentence:
                    sentences.append(sentence)
                    subtitles.extend(self._extract_sentence_markers(sentence))

            if code == 20000000:
                usage = item.get("usage") or usage
                continue

            if code not in (0, 20000000):
                raise DoubaoSpeechError(item.get("message") or "Doubao v3 stream request failed")

        if not audio_chunks:
            raise DoubaoSpeechError("Doubao v3 response did not include audio data")

        audio_bytes = b"".join(audio_chunks)
        audio_b64 = base64.b64encode(audio_bytes).decode("ascii")
        mime_type = self._resolve_mime_type(self.audio_format)
        return {
            "provider": "doubao_speech",
            "format": self.audio_format,
            "mime_type": mime_type,
            "audio_base64": audio_b64,
            "audio_data_url": f"data:{mime_type};base64,{audio_b64}",
            "trace_id": response.headers.get("X-Tt-Logid", ""),
            "extra_info": {
                "transport": "http_v3_stream",
                "subtitles": subtitles,
                "sentences": sentences,
                "usage": usage,
            },
        }

    def _synthesize_v1(self, text: str, voice_hint: dict[str, Any]) -> dict[str, Any]:
        payload = self._build_payload(text, voice_hint)
        response = self._session.post(
            f"{self.base_url}/api/v1/tts",
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()

        data = response.json()
        status_code = data.get("code")
        if status_code not in (3000, 0):
            raise DoubaoSpeechError(data.get("message") or "Doubao speech request failed")

        audio_b64 = (data.get("data") or "").strip()
        if not audio_b64:
            raise DoubaoSpeechError("Doubao speech response did not include audio data")

        mime_type = self._resolve_mime_type(self.audio_format)
        return {
            "provider": "doubao_speech",
            "format": self.audio_format,
            "mime_type": mime_type,
            "audio_base64": audio_b64,
            "audio_data_url": f"data:{mime_type};base64,{audio_b64}",
            "trace_id": data.get("reqid", ""),
            "extra_info": {
                **(data.get("addition") or {}),
                "transport": "http_v1",
            },
        }

    def _build_payload(self, text: str, voice_hint: dict[str, Any]) -> dict[str, Any]:
        speed_ratio = max(0.2, min(float(voice_hint.get("rate", 1.0)), 3.0))
        volume_ratio = max(0.1, min(float(voice_hint.get("volume", 1.0)), 3.0))
        pitch_ratio = max(0.1, min(float(voice_hint.get("pitch", 1.0)), 3.0))

        return {
            "app": {
                "appid": self.app_id,
                "token": "access_token",
                "cluster": voice_hint.get("cluster") or self.cluster,
            },
            "user": {
                "uid": voice_hint.get("uid") or self.uid,
            },
            "audio": {
                "voice_type": voice_hint.get("voice_id") or self.voice_id,
                "encoding": self.audio_format,
                "rate": 24000,
                "speed_ratio": round(speed_ratio, 2),
                "volume_ratio": round(volume_ratio, 2),
                "pitch_ratio": round(pitch_ratio, 2),
            },
            "request": {
                "reqid": str(uuid.uuid4()),
                "text": text,
                "text_type": "plain",
                "operation": "query",
                "silence_duration": 125,
            },
        }

    def _build_stream_payload(self, text: str, voice_hint: dict[str, Any]) -> dict[str, Any]:
        return {
            "req_params": {
                "text": text,
                "speaker": voice_hint.get("voice_id") or self.voice_id,
                "additions": json.dumps({
                    "disable_markdown_filter": True,
                    "enable_language_detector": True,
                    "enable_latex_tn": True,
                    "disable_default_bit_rate": True,
                    "max_length_to_filter_parenthesis": 0,
                    "cache_config": {
                        "text_type": 1,
                        "use_cache": True,
                    },
                }, ensure_ascii=False),
                "audio_params": {
                    "format": self.audio_format,
                    "sample_rate": 24000,
                },
            },
        }

    @staticmethod
    def _extract_sentence_markers(sentence: dict[str, Any]) -> list[dict[str, Any]]:
        markers = []
        for word in sentence.get("words") or []:
            text = str(word.get("text") or "").strip()
            start_time = word.get("start_time", word.get("startTime"))
            end_time = word.get("end_time", word.get("endTime"))
            if not text or start_time is None or end_time is None:
                continue
            markers.append({
                "text": text,
                "startTime": start_time,
                "endTime": end_time,
                "phonemes": word.get("phonemes") or [],
            })
        return markers

    @staticmethod
    def _resolve_mime_type(audio_format: str) -> str:
        normalized = str(audio_format or "mp3").lower()
        if normalized == "wav":
            return "audio/wav"
        if normalized == "ogg_opus":
            return "audio/ogg"
        if normalized == "pcm":
            return "audio/L16"
        return "audio/mpeg"
