"""Data contracts for LLM-generated log diagnoses."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Severity(StrEnum):
    """How urgent a finding is."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Finding(BaseModel):
    """A single problem spotted in the logs."""

    model_config = ConfigDict(extra="forbid")
    severity: Severity
    summary: str = Field(max_length=200)
    evidence: list[str] = Field(min_length=1, description="Raw log lines backing the finding")


class Diagnosis(BaseModel):
    """The full diagnosis returned for a log file."""

    model_config = ConfigDict(extra="forbid")
    findings: list[Finding]
    probable_cause: str
    suggested_commands: list[str]
