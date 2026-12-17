import json

import pytest

from log_diagnose.backends import Message
from log_diagnose.llm import DiagnosisError, diagnose

INVALID = json.dumps({"findings": [], "probable_cause": "missing commands"})


class FakeBackend:
    """Replies with canned answers and records every call."""

    def __init__(self, replies: list[str]) -> None:
        self._replies = iter(replies)
        self.calls: list[list[Message]] = []

    async def chat(self, system: str, messages: list[Message]) -> str:
        self.calls.append(list(messages))
        return next(self._replies)


async def test_valid_output_is_returned_on_first_try(valid_json: str) -> None:
    backend = FakeBackend([valid_json])

    diagnosis = await diagnose(backend, "some logs")

    assert diagnosis.findings[0].severity == "critical"
    assert len(backend.calls) == 1


async def test_invalid_output_triggers_one_retry_with_the_error(valid_json: str) -> None:
    backend = FakeBackend([INVALID, valid_json])

    await diagnose(backend, "some logs")

    assert len(backend.calls) == 2
    assert "failed validation" in backend.calls[1][-1]["content"]


async def test_two_invalid_outputs_raise_diagnosis_error() -> None:
    backend = FakeBackend([INVALID, INVALID])

    with pytest.raises(DiagnosisError):
        await diagnose(backend, "some logs")
