import json

import pytest
from pydantic import ValidationError

from log_diagnose.schemas import Diagnosis, Severity

VALID_DIAGNOSIS = {
    "findings": [
        {
            "severity": "critical",
            "summary": "Disk full on root partition",
            "evidence": ["kernel: EXT4-fs error: No space left on device"],
        }
    ],
    "probable_cause": "Log rotation is not configured, /var/log filled the disk.",
    "suggested_commands": ["df -h", "du -sh /var/log/*"],
}


def test_valid_json_string_is_parsed() -> None:
    diagnosis = Diagnosis.model_validate_json(json.dumps(VALID_DIAGNOSIS))

    assert diagnosis.findings[0].severity is Severity.CRITICAL
    assert len(diagnosis.suggested_commands) == 2


def test_unknown_severity_is_rejected() -> None:
    payload = json.loads(json.dumps(VALID_DIAGNOSIS))
    payload["findings"][0]["severity"] = "panic"

    with pytest.raises(ValidationError):
        Diagnosis.model_validate(payload)


def test_finding_without_evidence_is_rejected() -> None:
    payload = json.loads(json.dumps(VALID_DIAGNOSIS))
    payload["findings"][0]["evidence"] = []

    with pytest.raises(ValidationError):
        Diagnosis.model_validate(payload)


def test_unexpected_field_is_rejected() -> None:
    payload = json.loads(json.dumps(VALID_DIAGNOSIS))
    payload["confidence"] = "high"

    with pytest.raises(ValidationError):
        Diagnosis.model_validate(payload)
