"""Doubao transcription proxy helpers."""

from __future__ import annotations

import uuid
from typing import Any

import requests

from app.config import (
    DOUBAO_TRANSCRIPTION_APP_ID,
    DOUBAO_TRANSCRIPTION_BASE_URL,
    DOUBAO_TRANSCRIPTION_MODEL_NAME,
    DOUBAO_TRANSCRIPTION_RESOURCE_ID,
    DOUBAO_TRANSCRIPTION_TOKEN,
    DOUBAO_TRANSCRIPTION_UID,
)


class DoubaoTranscriptionError(Exception):
    """Raised when Doubao transcription fails."""


class DoubaoTranscriptionService:
    """Call Doubao big-ASR flash recognition and normalize the response."""

    def __init__(
        self,
        app_id: str | None = None,
        token: str | None = None,
        base_url: str | None = None,
        resource_id: str | None = None,
        model_name: str | None = None,
        uid: str | None = None,
        timeout: int = 60,
        session: requests.Session | None = None,
    ) -> None:
        self.app_id = app_id or DOUBAO_TRANSCRIPTION_APP_ID
        self.token = token or DOUBAO_TRANSCRIPTION_TOKEN
        self.base_url = (base_url or DOUBAO_TRANSCRIPTION_BASE_URL).rstrip("/")
        self.resource_id = resource_id or DOUBAO_TRANSCRIPTION_RESOURCE_ID
        self.model_name = model_name or DOUBAO_TRANSCRIPTION_MODEL_NAME
        self.uid = uid or DOUBAO_TRANSCRIPTION_UID
        self.timeout = timeout
        self._session = session or requests.Session()

    def is_configured(self) -> bool:
        return bool(self.app_id and self.token)

    def get_provider_meta(self) -> dict[str, Any]:
        return {
            "provider": "doubao_transcription",
            "configured": self.is_configured(),
            "app_id": self.app_id,
            "resource_id": self.resource_id,
            "model_name": self.model_name,
        }

    def transcribe(
        self,
        audio_base64: str,
        audio_format: str = "wav",
        language: str = "zh-CN",
        sample_rate: int = 16000,
    ) -> dict[str, Any]:
        if not self.is_configured():
            raise DoubaoTranscriptionError("Doubao transcription is not configured")
        if not audio_base64:
            raise DoubaoTranscriptionError("Doubao transcription requires audio data")

        request_id = str(uuid.uuid4())
        response = self._session.post(
            f"{self.base_url}/api/v3/auc/bigmodel/recognize/flash",
            headers={
                "X-Api-App-Key": self.app_id,
                "X-Api-Access-Key": self.token,
                "X-Api-Resource-Id": self.resource_id,
                "X-Api-Request-Id": request_id,
                "X-Api-Sequence": "-1",
                "Content-Type": "application/json",
            },
            json={
                "user": {
                    "uid": self.uid,
                },
                "audio": {
                    "data": audio_base64,
                    "format": audio_format,
                    "rate": sample_rate,
                },
                "request": {
                    "model_name": self.model_name,
                    "language": language,
                },
            },
            timeout=self.timeout,
        )
        response.raise_for_status()

        status_code = str(response.headers.get("X-Api-Status-Code", ""))
        if status_code not in ("20000000", "20000003"):
            raise DoubaoTranscriptionError(response.headers.get("X-Api-Message") or "Doubao transcription request failed")

        payload = response.json()
        result = payload.get("result") or {}
        return {
            "provider": "doubao_transcription",
            "text": result.get("text", "") or "",
            "utterances": result.get("utterances") or [],
            "audio_info": payload.get("audio_info") or {},
            "trace_id": response.headers.get("X-Tt-Logid", ""),
            "status_code": status_code,
        }
