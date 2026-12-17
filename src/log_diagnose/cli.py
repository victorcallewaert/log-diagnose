"""Command-line interface: `log-diagnose analyze <file>`."""

import asyncio
from collections import deque
from pathlib import Path
from typing import Annotated

import httpx
import typer

from log_diagnose.backends import BackendError
from log_diagnose.config import Settings
from log_diagnose.llm import DiagnosisError, build_backend, diagnose, make_http_client
from log_diagnose.safety import enforce_safety
from log_diagnose.schemas import Diagnosis

app = typer.Typer(help="Diagnose Linux logs with an LLM.", no_args_is_help=True)


@app.callback()
def main() -> None:
    """Diagnose Linux logs with an LLM and get validated JSON back."""


def read_tail(path: Path, lines: int) -> str:
    """Return the last `lines` lines of a file without loading it all in memory."""
    with path.open(encoding="utf-8", errors="replace") as handle:
        return "".join(deque(handle, maxlen=lines))


async def _run(log_text: str) -> Diagnosis:
    settings = Settings()
    async with make_http_client() as http:
        backend = build_backend(settings, http)
        return await diagnose(backend, log_text)


@app.command()
def analyze(
    log_file: Annotated[
        Path,
        typer.Argument(exists=True, dir_okay=False, readable=True, help="Log file to analyze."),
    ],
    lines: Annotated[
        int, typer.Option(min=1, max=2000, help="Only send the last N lines to the model.")
    ] = 200,
) -> None:
    """Analyze LOG_FILE and print the diagnosis as JSON on stdout."""
    log_text = read_tail(log_file, lines)
    if not log_text.strip():
        typer.echo("Error: log file is empty", err=True)
        raise typer.Exit(code=1)

    try:
        diagnosis = asyncio.run(_run(log_text))
    except (DiagnosisError, BackendError, httpx.HTTPError) as exc:
        typer.echo(f"Error: {type(exc).__name__}: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    diagnosis, overrides = enforce_safety(diagnosis)
    if overrides:
        typer.echo(f"Warning: relabeled {overrides} command(s) as destructive", err=True)

    typer.echo(diagnosis.model_dump_json(indent=2))
