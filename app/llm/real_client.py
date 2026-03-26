"""Real LLM client."""

import json
import time
from typing import Dict

import requests


class RealLLMClient:
    """Real LLM client supporting OpenAI-compatible, Google, and MiniMax APIs."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4",
        timeout: int = 60,
        max_retries: int = 3,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.fallback_model = "MiniMax-M2.5-highspeed"

        self._is_google = "generativelanguage.googleapis.com" in base_url or "google" in base_url.lower()
        self._is_minimax = "minimax" in base_url.lower()

        self._session = requests.Session()
        if self._is_google:
            self._session.headers.update({"Content-Type": "application/json"})
        else:
            self._session.headers.update({
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            })

    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        return self._generate_with_retry(
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def generate_with_messages(
        self,
        messages: list[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        return self._generate_with_retry(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def _generate_with_retry(
        self,
        messages: list[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        last_error = None

        for attempt in range(self.max_retries):
            try:
                if self._is_google:
                    response = self._generate_google(messages, temperature, max_tokens)
                elif self._is_minimax:
                    response = self._generate_minimax(messages, temperature, max_tokens)
                else:
                    response = self._generate_openai(messages, temperature, max_tokens)

                if response is None:
                    if attempt < self.max_retries - 1:
                        time.sleep(2 ** attempt)
                        continue
                    raise LLMRequestError("Rate limited after retries")

                return response

            except requests.exceptions.Timeout:
                last_error = LLMTimeoutError("LLM request timeout")
            except requests.exceptions.RequestException as exc:
                last_error = LLMRequestError(f"LLM request failed: {str(exc)}")
            except (KeyError, json.JSONDecodeError, TypeError) as exc:
                last_error = LLMResponseError(f"Invalid LLM response: {str(exc)}")

            if not isinstance(last_error, LLMRequestError) or "429" not in str(last_error):
                raise last_error

        raise last_error

    def _generate_openai(
        self,
        messages: list[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        response = self._session.post(
            f"{self.base_url}/chat/completions",
            json={
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=self.timeout,
        )

        if response.status_code == 429:
            return None

        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def _generate_google(
        self,
        messages: list[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        contents = []
        for msg in messages:
            role = "user" if msg["role"] == "user" else "model"
            contents.append({"role": role, "parts": [{"text": msg["content"]}]})

        response = self._session.post(
            f"{self.base_url}/v1beta/models/{self.model}:generateContent",
            json={
                "contents": contents,
                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
            },
            timeout=self.timeout,
            params={"key": self.api_key},
        )

        if response.status_code == 429:
            return None

        response.raise_for_status()
        data = response.json()

        if "candidates" in data and len(data["candidates"]) > 0:
            return data["candidates"][0]["content"]["parts"][0]["text"]
        raise LLMResponseError(f"Google response error: {data}")

    def _generate_minimax(
        self,
        messages: list[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        candidate_models = [self.model]
        if self.fallback_model and self.fallback_model not in candidate_models:
            candidate_models.append(self.fallback_model)

        last_error = None
        for model_name in candidate_models:
            try:
                return self._generate_minimax_with_model(
                    model_name=model_name,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except LLMResponseError as exc:
                last_error = exc
                if "not support model" in str(exc).lower():
                    continue
                raise

        raise last_error or LLMResponseError("MiniMax response error")

    def _generate_minimax_with_model(
        self,
        model_name: str,
        messages: list[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        base = self.base_url.rstrip("/")
        if base.endswith("/v1"):
            base = base[:-3]

        response = self._session.post(
            f"{base}/v1/text/chatcompletion_v2",
            json={
                "model": model_name,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=self.timeout,
        )

        if response.status_code == 429:
            return None

        if response.status_code == 404:
            response = self._session.post(
                f"{base}/v1/text/chatcompletion_pro",
                json={
                    "model": model_name,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
                timeout=self.timeout,
            )

        response.raise_for_status()
        data = response.json()
        base_resp = data.get("base_resp") or {}
        status_code = base_resp.get("status_code")
        status_msg = str(base_resp.get("status_msg") or "").strip()

        choices = data.get("choices") or []
        if isinstance(choices, list) and choices:
            message = (choices[0] or {}).get("message") or {}
            content = message.get("content")
            if content:
                return content

        reply = data.get("reply")
        if isinstance(reply, str) and reply.strip():
            return reply

        if status_code not in (None, 0):
            raise LLMResponseError(
                f"MiniMax response error ({status_code}) for model {model_name}: {status_msg}"
            )

        raise LLMResponseError(f"MiniMax response error for model {model_name}: {data}")


class LLMError(Exception):
    pass


class LLMTimeoutError(LLMError):
    pass


class LLMRequestError(LLMError):
    pass


class LLMResponseError(LLMError):
    pass
