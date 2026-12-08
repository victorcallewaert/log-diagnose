import json
from typing import Any

import httpx
import pytest

from log_diagnose.llm import DiagnosisError, OllamaClient

VALID = json.dumps(
    {
        "findings": [
            {
                "severity": "critical",
                "summary": "Root filesystem remounted read-only",
                "evidence": ["kernel: EXT4-fs error (device sda1): Detected aborted journal"],
            }
        ],
        "probable_cause": "Filesystem errors forced a read-only remount.",
        "suggested_commands": ["dmesg | tail -50", "sudo fsck /dev/sda1"],
    }
)
INVALID = json.dumps({"findings": [], "probable_cause": "missing commands"})


def make_client(replies: list[str]) -> tuple[OllamaClient, list[dict[str, Any]]]:
    """Return a client backed by a fake Ollama that answers with `replies` in order."""
    calls: list[dict[str, Any]] = []
    queue = iter(replies)

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(200, json={"message": {"role": "assistant", "content": next(queue)}})

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://test")
    return OllamaClient(http), calls


async def test_valid_output_is_returned_on_first_try() -> None:
    client, calls = make_client([VALID])

    diagnosis = await client.diagnose("some logs")

    assert diagnosis.findings[0].summary == "Root filesystem remounted read-only"
    assert len(calls) == 1
    assert calls[0]["stream"] is False
    assert "properties" in calls[0]["format"]


async def test_invalid_output_triggers_one_retry_with_the_error() -> None:
    client, calls = make_client([INVALID, VALID])

    diagnosis = await client.diagnose("some logs")

    assert diagnosis.probable_cause.startswith("Filesystem")
    assert len(calls) == 2
    assert "failed validation" in calls[1]["messages"][-1]["content"]


async def test_two_invalid_outputs_raise_diagnosis_error() -> None:
    client, _ = make_client([INVALID, INVALID])

    with pytest.raises(DiagnosisError):
        await client.diagnose("some logs")
