from typing import Any

import pytest

from log_diagnose.safety import enforce_safety, is_destructive
from log_diagnose.schemas import Diagnosis, Risk


@pytest.mark.parametrize(
    "command",
    [
        "fsck -f /dev/sda1",
        "sudo umount /dev/sda1 && fsck.ext4 -f /dev/sda1",
        "rm -rf /var/log/old",
        "systemctl restart nginx",
        "mount -o remount,rw /",
        "chmod 664 /var/log/nginx/access.log",
        "echo 1 > /proc/sys/vm/drop_caches",
    ],
)
def test_destructive_commands_are_detected(command: str) -> None:
    assert is_destructive(command)


@pytest.mark.parametrize(
    "command",
    [
        "dmesg -T | tail -50",
        "df -h",
        "journalctl -u nginx --no-pager",
        "systemctl status nginx",
        "smartctl -a /dev/sda",
        "findmnt -no TARGET,OPTIONS /dev/sda1",
        "grep -i error /var/log/syslog 2>/dev/null",
    ],
)
def test_read_only_commands_are_not_flagged(command: str) -> None:
    assert not is_destructive(command)


def test_enforce_safety_relabels_only_mislabeled_commands(valid_payload: dict[str, Any]) -> None:
    valid_payload["suggested_commands"] = [
        {"command": "df -h", "risk": "read_only", "purpose": "Check disk usage"},
        {"command": "fsck -f /dev/sda1", "risk": "read_only", "purpose": "Repair"},
        {"command": "reboot", "risk": "destructive", "purpose": "Restart the host"},
    ]
    diagnosis = Diagnosis.model_validate(valid_payload)

    fixed, overrides = enforce_safety(diagnosis)

    assert overrides == 1
    assert [c.risk for c in fixed.suggested_commands] == [
        Risk.READ_ONLY,
        Risk.DESTRUCTIVE,
        Risk.DESTRUCTIVE,
    ]
    assert diagnosis.suggested_commands[1].risk is Risk.READ_ONLY
