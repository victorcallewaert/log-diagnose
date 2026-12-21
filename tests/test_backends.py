import json
from typing import Any

import httpx
import pytest

from log_diagnose.backends import AnthropicBackend, BackendError, OllamaBackend


def recording_client(reply: dict[str, Any]) -> tuple[httpx.AsyncClient, list[httpx.Request]]:
    """HTTP client that records requests and always answers `reply`."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=reply)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler)), requests


async def test_ollama_puts_system_prompt_first_and_sends_schema() -> None:
    http, requests = recording_client({"message": {"content": "{}"}})
    backend = OllamaBackend(http, "http://ollama:11434", "qwen2.5:3b")

    assert await backend.chat("be an SRE", [{"role": "user", "content": "logs"}]) == "{}"

    body = json.loads(requests[0].content)
    assert str(requests[0].url) == "http://ollama:11434/api/chat"
    assert body["messages"][0] == {"role": "system", "content": "be an SRE"}
    assert "properties" in body["format"]


async def test_anthropic_sends_auth_header_and_clean_schema() -> None:
    reply = {"content": [{"type": "text", "text": "{}"}], "stop_reason": "end_turn"}
    http, requests = recording_client(reply)
    backend = AnthropicBackend(http, api_key="fake-key", model="claude-haiku-5-5")

    assert await backend.chat("be an SRE", [{"role": "user", "content": "logs"}]) == "{}"

    body = json.loads(requests[0].content)
    assert requests[0].headers["x-api-key"] == "fake-key"
    assert body["system"] == "be an SRE"
    assert "maxLength" not in json.dumps(body["output_config"])


async def test_anthropic_truncated_response_raises_with_its_tail() -> None:
    reply = {
        "content": [{"type": "text", "text": '{"findings": [{"severity": "info", "summ'}],
        "stop_reason": "max_tokens",
    }
    http, _ = recording_client(reply)
    backend = AnthropicBackend(http, api_key="fake-key", model="claude-haiku-5-5")

    with pytest.raises(BackendError, match="max_tokens.*summ"):
        await backend.chat("be an SRE", [{"role": "user", "content": "logs"}])
