from typing import Any

import pytest
from pydantic import ValidationError

from log_diagnose.schemas import Diagnosis, Risk, Severity


def test_valid_json_string_is_parsed(valid_json: str) -> None:
    diagnosis = Diagnosis.model_validate_json(valid_json)

    assert diagnosis.findings[0].severity is Severity.CRITICAL
    assert diagnosis.suggested_commands[0].risk is Risk.READ_ONLY


def test_unknown_severity_is_rejected(valid_payload: dict[str, Any]) -> None:
    valid_payload["findings"][0]["severity"] = "panic"

    with pytest.raises(ValidationError):
        Diagnosis.model_validate(valid_payload)


def test_finding_without_evidence_is_rejected(valid_payload: dict[str, Any]) -> None:
    valid_payload["findings"][0]["evidence"] = []

    with pytest.raises(ValidationError):
        Diagnosis.model_validate(valid_payload)


def test_unexpected_field_is_rejected(valid_payload: dict[str, Any]) -> None:
    valid_payload["confidence"] = "high"

    with pytest.raises(ValidationError):
        Diagnosis.model_validate(valid_payload)


def test_command_without_risk_is_rejected(valid_payload: dict[str, Any]) -> None:
    del valid_payload["suggested_commands"][0]["risk"]

    with pytest.raises(ValidationError):
        Diagnosis.model_validate(valid_payload)


def test_risk_label_used_as_command_is_rejected(valid_payload: dict[str, Any]) -> None:
    valid_payload["suggested_commands"][0]["command"] = "read_only"

    with pytest.raises(ValidationError, match="not a risk label"):
        Diagnosis.model_validate(valid_payload)
