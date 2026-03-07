"""Real LLM Client - 真实 LLM 调用"""

import json
import time
from typing import Optional, Dict, Any

import requests


class RealLLMClient:
    """真实 LLM 客户端 - 支持 OpenAI, Google Gemini, MiniMax"""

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

        # 检测 API 类型
        self._is_google = "generativelanguage.googleapis.com" in base_url or "google" in base_url.lower()
        self._is_minimax = "minimax" in base_url.lower()

        self._session = requests.Session()
        if self._is_google:
            self._session.headers.update({"Content-Type": "application/json"})
        elif self._is_minimax:
            self._session.headers.update({
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            })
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
        """调用 LLM 生成回复"""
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
        """使用消息历史调用 LLM"""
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
        """带重试的生成"""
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
                        wait_time = 2 ** attempt
                        print(f"Rate limited, waiting {wait_time}s...")
                        time.sleep(wait_time)
                        continue
                    raise LLMRequestError("Rate limited after retries")

                return response

            except requests.exceptions.Timeout:
                last_error = LLMTimeoutError("LLM request timeout")
            except requests.exceptions.RequestException as e:
                last_error = LLMRequestError(f"LLM request failed: {str(e)}")
            except (KeyError, json.JSONDecodeError) as e:
                last_error = LLMResponseError(f"Invalid LLM response: {str(e)}")

            if not isinstance(last_error, LLMRequestError) or "429" not in str(last_error):
                raise last_error

        raise last_error

    def _generate_openai(
        self,
        messages: list[Dict[str, str]],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """OpenAI 格式调用"""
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
        """Google Gemini 格式调用"""
        contents = []
        for msg in messages:
            role = "user" if msg["role"] == "user" else "model"
            contents.append({"role": role, "parts": [{"text": msg["content"]}]})

        response = self._session.post(
            f"{self.base_url}/v1beta/models/{self.model}:generateContent",
            json={
                "contents": contents,
                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}
            },
            timeout=self.timeout,
            params={"key": self.api_key}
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
        """MiniMax 格式调用"""
        # MiniMax 需要特定的模型名称格式
        model_name = self.model

        # 避免 URL 重复拼接 /v1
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
            # 尝试其他端点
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

        if "choices" in data and len(data["choices"]) > 0:
            return data["choices"][0]["message"]["content"]
        raise LLMResponseError(f"MiniMax response error: {data}")


class LLMError(Exception):
    pass


class LLMTimeoutError(LLMError):
    pass


class LLMRequestError(LLMError):
    pass


class LLMResponseError(LLMError):
    pass
