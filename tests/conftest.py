import json
from typing import Any

import pytest


@pytest.fixture
def valid_payload() -> dict[str, Any]:
    """A fresh, valid Diagnosis payload. Each test gets its own copy."""
    return {
        "findings": [
            {
                "severity": "critical",
                "summary": "Root filesystem remounted read-only",
                "evidence": ["kernel: EXT4-fs (sda1): Remounting filesystem read-only"],
            }
        ],
        "probable_cause": "Filesystem errors forced a read-only remount.",
        "suggested_commands": [
            {"command": "dmesg -T | tail -50", "risk": "read_only", "purpose": "Read kernel errors"}
        ],
    }


@pytest.fixture
def valid_json(valid_payload: dict[str, Any]) -> str:
    """The same payload, serialized the way a model would return it."""
    return json.dumps(valid_payload)
