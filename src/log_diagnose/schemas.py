"""Data contracts for LLM-generated log diagnoses."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Severity(StrEnum):
    """How urgent a finding is."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Risk(StrEnum):
    """Whether running a command can change the system."""

    READ_ONLY = "read_only"
    DESTRUCTIVE = "destructive"


class Finding(BaseModel):
    """A single problem spotted in the logs."""

    model_config = ConfigDict(extra="forbid")

    severity: Severity
    summary: str = Field(max_length=200)
    evidence: list[str] = Field(min_length=1, description="Raw log lines backing the finding")


class Command(BaseModel):
    """A shell command the operator could run next."""

    model_config = ConfigDict(extra="forbid")
    command: str = Field(
        min_length=1,
        description="The exact shell command to run, for example 'df -h /var'",
    )
    risk: Risk = Field(
        description="read_only if it only inspects the system, destructive if it changes any state"
    )
    purpose: str = Field(max_length=150, description="Why this command helps")

    @field_validator("command")
    @classmethod
    def command_is_not_a_label(cls, value: str) -> str:
        if value.strip() in {risk.value for risk in Risk}:
            raise ValueError("command must be a real shell command, not a risk label")
        return value


class Diagnosis(BaseModel):
    """The full diagnosis returned for a log file."""

    model_config = ConfigDict(extra="forbid")

    findings: list[Finding]
    probable_cause: str
    suggested_commands: list[Command]
