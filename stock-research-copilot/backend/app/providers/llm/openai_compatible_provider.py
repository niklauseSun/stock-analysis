from collections.abc import Mapping, Sequence
from typing import Any
from uuid import uuid4

import httpx
from pydantic import SecretStr

from app.providers.llm.base import LLMProvider, LLMProviderError, LLMResponse, LLMUsage


class OpenAICompatibleProvider(LLMProvider):
    """OpenAI-compatible Chat Completions provider.

    Many vendors expose an OpenAI-compatible `/chat/completions` endpoint. This
    adapter keeps the rest of the application independent from the actual vendor
    while preserving token usage and request identifiers for audit logs.
    """

    def __init__(
        self,
        *,
        base_url: str,
        api_key: SecretStr,
        model: str,
        timeout_seconds: float,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._client = client

    @property
    def model_name(self) -> str:
        return self._model

    def generate_text(self, prompt: str) -> LLMResponse:
        payload = {
            "model": self._model,
            "messages": [{"role": "user", "content": prompt}],
        }
        headers = {
            "Authorization": f"Bearer {self._api_key.get_secret_value()}",
            "Content-Type": "application/json",
        }

        try:
            if self._client is not None:
                response = self._client.post(
                    self._chat_completions_url,
                    json=payload,
                    headers=headers,
                    timeout=self._timeout_seconds,
                )
            else:
                with httpx.Client(timeout=self._timeout_seconds) as client:
                    response = client.post(
                        self._chat_completions_url,
                        json=payload,
                        headers=headers,
                    )
        except httpx.HTTPError as exc:
            raise LLMProviderError("OpenAI-compatible LLM request failed") from exc

        if response.status_code >= 400:
            raise LLMProviderError(
                f"OpenAI-compatible LLM request failed with status {response.status_code}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMProviderError("OpenAI-compatible LLM returned invalid JSON") from exc

        return self._parse_response(data)

    @property
    def _chat_completions_url(self) -> str:
        return f"{self._base_url}/chat/completions"

    def _parse_response(self, data: Mapping[str, Any]) -> LLMResponse:
        choices = data.get("choices")
        if not isinstance(choices, Sequence) or not choices:
            raise LLMProviderError("OpenAI-compatible LLM returned no choices")

        first_choice = choices[0]
        if not isinstance(first_choice, Mapping):
            raise LLMProviderError("OpenAI-compatible LLM returned an invalid choice")

        message = first_choice.get("message")
        if not isinstance(message, Mapping):
            raise LLMProviderError("OpenAI-compatible LLM returned an invalid message")

        text = self._coerce_content(message.get("content"))
        if not text:
            raise LLMProviderError("OpenAI-compatible LLM returned empty content")

        usage = self._parse_usage(data.get("usage"))
        request_id = str(data.get("request_id") or data.get("id") or f"llm_{uuid4().hex}")
        model_name = str(data.get("model") or self._model)

        return LLMResponse(
            text=text,
            model_name=model_name,
            request_id=request_id,
            usage=usage,
        )

    def _coerce_content(self, content: Any) -> str:
        if isinstance(content, str):
            return content.strip()

        if isinstance(content, Sequence) and not isinstance(content, (bytes, bytearray)):
            text_parts: list[str] = []
            for part in content:
                if isinstance(part, Mapping) and isinstance(part.get("text"), str):
                    text_parts.append(part["text"])
            return "\n".join(text_parts).strip()

        return ""

    def _parse_usage(self, usage: Any) -> LLMUsage:
        if not isinstance(usage, Mapping):
            return LLMUsage()

        prompt_tokens = self._as_int(usage.get("prompt_tokens"))
        completion_tokens = self._as_int(usage.get("completion_tokens"))
        total_tokens = self._as_int(usage.get("total_tokens"))
        if total_tokens == 0 and (prompt_tokens or completion_tokens):
            total_tokens = prompt_tokens + completion_tokens

        return LLMUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
        )

    def _as_int(self, value: Any) -> int:
        if isinstance(value, bool):
            return 0
        if isinstance(value, int):
            return max(0, value)
        if isinstance(value, str) and value.isdigit():
            return int(value)
        return 0
