"""Deterministic safety net on top of the model's own risk labels."""

import re

from log_diagnose.schemas import Command, Diagnosis, Risk

DESTRUCTIVE_PATTERNS = [
    r"\b(fsck|e2fsck|mkfs(\.\w+)?|dd|rm|shred|wipefs|parted|fdisk)\b",
    r"\b(umount|reboot|shutdown|poweroff|halt|kill|killall|pkill)\b",
    r"\b(chmod|chown|chgrp|truncate|mv|cp)\b",
    r"\bmount\b.*\bremount\b",
    r"\bsystemctl\s+(start|stop|restart|reload|enable|disable|mask|kill)\b",
    r"\b(apt|apt-get|dnf|yum)\s+(install|remove|purge|upgrade)\b",
    r"\b(iptables|ufw|nft)\b",
    r"(^|\s)>\s*\S",
]
_DESTRUCTIVE = re.compile("|".join(DESTRUCTIVE_PATTERNS))


def is_destructive(command: str) -> bool:
    """True if the command matches a known state-changing pattern."""
    return _DESTRUCTIVE.search(command) is not None


def enforce_safety(diagnosis: Diagnosis) -> tuple[Diagnosis, int]:
    """Relabel known-destructive commands that the model marked read_only.

    Returns the corrected diagnosis and how many labels were overridden.
    """
    fixed: list[Command] = []
    overrides = 0
    for command in diagnosis.suggested_commands:
        if command.risk is Risk.READ_ONLY and is_destructive(command.command):
            fixed.append(command.model_copy(update={"risk": Risk.DESTRUCTIVE}))
            overrides += 1
        else:
            fixed.append(command)
    return diagnosis.model_copy(update={"suggested_commands": fixed}), overrides
