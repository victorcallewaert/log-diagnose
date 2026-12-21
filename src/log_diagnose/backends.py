"""Model backends: each one turns a chat history into a JSON string."""

from typing import Any

import httpx

from log_diagnose.schemas import Diagnosis

Message = dict[str, str]

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
UNSUPPORTED_BY_ANTHROPIC = {"maxLength", "minLength", "minimum", "maximum"}


class BackendError(Exception):
    """Raised when a backend returns an unusable response."""


def strip_keys(node: Any, keys: set[str]) -> Any:
    """Recursively drop JSON Schema keywords a provider does not support."""
    if isinstance(node, dict):
        return {k: strip_keys(v, keys) for k, v in node.items() if k not in keys}
    if isinstance(node, list):
        return [strip_keys(item, keys) for item in node]
    return node


class OllamaBackend:
    """Local model served by Ollama, constrained by a JSON Schema grammar."""

    def __init__(self, http: httpx.AsyncClient, base_url: str, model: str) -> None:
        self._http = http
        self._base_url = base_url
        self._model = model

    async def chat(self, system: str, messages: list[Message]) -> str:
        response = await self._http.post(
            f"{self._base_url}/api/chat",
            json={
                "model": self._model,
                "messages": [{"role": "system", "content": system}, *messages],
                "format": Diagnosis.model_json_schema(),
                "stream": False,
                "options": {"temperature": 0},
            },
        )
        response.raise_for_status()
        content: str = response.json()["message"]["content"]
        return content


class AnthropicBackend:
    """Claude via the Messages API with JSON structured outputs."""

    def __init__(
        self, http: httpx.AsyncClient, api_key: str, model: str, max_tokens: int = 1024
    ) -> None:
        self._http = http
        self._api_key = api_key
        self._model = model
        self._max_tokens = max_tokens

    async def chat(self, system: str, messages: list[Message]) -> str:
        schema = strip_keys(Diagnosis.model_json_schema(), UNSUPPORTED_BY_ANTHROPIC)
        response = await self._http.post(
            ANTHROPIC_URL,
            headers={"x-api-key": self._api_key, "anthropic-version": ANTHROPIC_VERSION},
            json={
                "model": self._model,
                "max_tokens": self._max_tokens,
                "system": system,
                "messages": messages,
                "output_config": {"format": {"type": "json_schema", "schema": schema}},
            },
        )
        response.raise_for_status()
        data = response.json()
        text = "".join(block["text"] for block in data["content"] if block["type"] == "text")
        if data["stop_reason"] in {"max_tokens", "refusal"}:
            raise BackendError(
                f"Unusable response, stop_reason={data['stop_reason']}, "
                f"{len(text)} chars, ends with: {text[-300:]!r}"
            )
        return text
