import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from log_diagnose import cli
from log_diagnose.backends import Message

runner = CliRunner()


class FakeBackend:
    def __init__(self, reply: str) -> None:
        self._reply = reply

    async def chat(self, system: str, messages: list[Message]) -> str:
        return self._reply


@pytest.fixture
def log_file(tmp_path: Path) -> Path:
    path = tmp_path / "app.log"
    path.write_text("kernel: no space left on device\n")
    return path


def test_analyze_prints_valid_json(
    log_file: Path, valid_json: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "build_backend", lambda settings, http: FakeBackend(valid_json))

    result = runner.invoke(cli.app, ["analyze", str(log_file)])

    assert result.exit_code == 0
    assert json.loads(result.stdout)["findings"][0]["severity"] == "critical"


def test_analyze_relabels_destructive_commands_and_warns_on_stderr(
    log_file: Path, valid_payload: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    valid_payload["suggested_commands"][0] = {
        "command": "fsck -f /dev/sda1",
        "risk": "read_only",
        "purpose": "Repair the filesystem",
    }
    reply = json.dumps(valid_payload)
    monkeypatch.setattr(cli, "build_backend", lambda settings, http: FakeBackend(reply))

    result = runner.invoke(cli.app, ["analyze", str(log_file)])

    assert result.exit_code == 0
    assert json.loads(result.stdout)["suggested_commands"][0]["risk"] == "destructive"
    assert "relabeled 1 command" in result.stderr


def test_analyze_exits_with_1_when_model_output_is_invalid(
    log_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli, "build_backend", lambda settings, http: FakeBackend("{}"))

    result = runner.invoke(cli.app, ["analyze", str(log_file)])

    assert result.exit_code == 1
    assert "Error" in result.output


def test_analyze_rejects_missing_file() -> None:
    result = runner.invoke(cli.app, ["analyze", "/does/not/exist.log"])

    assert result.exit_code == 2


def test_read_tail_keeps_only_last_lines(tmp_path: Path) -> None:
    path = tmp_path / "big.log"
    path.write_text("".join(f"line {i}\n" for i in range(1000)))

    assert cli.read_tail(path, 2) == "line 998\nline 999\n"
