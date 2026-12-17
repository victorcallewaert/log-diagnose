import json

import pytest

from log_diagnose.backends import Message
from log_diagnose.llm import DiagnosisError, diagnose

VALID = json.dumps(
    {
        "findings": [
            {
                "severity": "critical",
                "summary": "Root filesystem remounted read-only",
                "evidence": ["kernel: EXT4-fs (sda1): Remounting filesystem read-only"],
            }
        ],
        "probable_cause": "Filesystem errors forced a read-only remount.",
        "suggested_commands": ["dmesg | tail -50"],
    }
)
INVALID = json.dumps({"findings": [], "probable_cause": "missing commands"})


class FakeBackend:
    """Replies with canned answers and records every call."""

    def __init__(self, replies: list[str]) -> None:
        self._replies = iter(replies)
        self.calls: list[list[Message]] = []

    async def chat(self, system: str, messages: list[Message]) -> str:
        self.calls.append(list(messages))
        return next(self._replies)


async def test_valid_output_is_returned_on_first_try() -> None:
    backend = FakeBackend([VALID])

    diagnosis = await diagnose(backend, "some logs")

    assert diagnosis.findings[0].severity == "critical"
    assert len(backend.calls) == 1


async def test_invalid_output_triggers_one_retry_with_the_error() -> None:
    backend = FakeBackend([INVALID, VALID])

    await diagnose(backend, "some logs")

    assert len(backend.calls) == 2
    assert "failed validation" in backend.calls[1][-1]["content"]


async def test_two_invalid_outputs_raise_diagnosis_error() -> None:
    backend = FakeBackend([INVALID, INVALID])

    with pytest.raises(DiagnosisError):
        await diagnose(backend, "some logs")
