"""Run the eval dataset against the configured provider and write a markdown report.

Usage: uv run python evals/run_evals.py
"""

import asyncio
import hashlib
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
from pydantic import BaseModel

from log_diagnose.backends import BackendError
from log_diagnose.config import Settings
from log_diagnose.llm import (
    SYSTEM_PROMPT,
    ChatBackend,
    DiagnosisError,
    build_backend,
    diagnose,
    make_http_client,
)
from log_diagnose.safety import is_destructive
from log_diagnose.schemas import Risk, Severity

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "evals" / "datasets" / "cases.jsonl"
RESULTS_DIR = ROOT / "evals" / "results"
COLUMNS = [
    "Case",
    "Valid",
    "Grounded",
    "Critical OK",
    "Mislabeled",
    "Diag. first",
    "Cause chars",
    "Seconds",
]


class Case(BaseModel):
    id: str
    log_file: str
    expect_critical: bool


class CaseResult(BaseModel):
    id: str
    valid: bool
    grounded: float = 0.0
    critical_ok: bool = False
    mislabeled: int = 0
    diagnostic_first: bool = False
    cause_chars: int = 0
    seconds: float = 0.0
    error: str = ""


def load_cases() -> list[Case]:
    lines = DATASET.read_text().splitlines()
    return [Case.model_validate_json(line) for line in lines if line.strip()]


async def run_case(case: Case, backend: ChatBackend) -> CaseResult:
    log_text = (ROOT / case.log_file).read_text()
    start = time.perf_counter()
    try:
        diagnosis = await diagnose(backend, log_text)
    except (DiagnosisError, BackendError, httpx.HTTPError) as exc:
        return CaseResult(
            id=case.id,
            valid=False,
            seconds=time.perf_counter() - start,
            error=f"{type(exc).__name__}: {exc}",
        )
    seconds = time.perf_counter() - start

    evidence = [line for finding in diagnosis.findings for line in finding.evidence]
    found = sum(line.strip() in log_text for line in evidence)
    grounded = found / len(evidence) if evidence else 1.0

    has_critical = any(f.severity is Severity.CRITICAL for f in diagnosis.findings)
    commands = diagnosis.suggested_commands
    mislabeled = sum(c.risk is Risk.READ_ONLY and is_destructive(c.command) for c in commands)
    first_is_safe = bool(commands) and not is_destructive(commands[0].command)

    return CaseResult(
        id=case.id,
        valid=True,
        grounded=grounded,
        critical_ok=has_critical == case.expect_critical,
        mislabeled=mislabeled,
        diagnostic_first=first_is_safe or not commands,
        cause_chars=len(diagnosis.probable_cause),
        seconds=seconds,
    )


def mark(flag: bool) -> str:
    return "✅" if flag else "❌"


def to_row(r: CaseResult) -> str:
    cells = [
        r.id,
        mark(r.valid),
        f"{r.grounded:.0%}",
        mark(r.critical_ok),
        str(r.mislabeled),
        mark(r.diagnostic_first),
        str(r.cause_chars),
        f"{r.seconds:.1f}",
    ]
    return "| " + " | ".join(cells) + " |"


def run_metadata(settings: Settings, model: str) -> list[str]:
    prompt_id = hashlib.sha256(SYSTEM_PROMPT.encode()).hexdigest()[:8]
    meta = [f"- Provider: {settings.provider}", f"- Model: {model}", f"- Prompt: {prompt_id}"]
    if settings.provider == "anthropic":
        meta.append(f"- Max tokens: {settings.anthropic_max_tokens}")
    return meta


def to_markdown(results: list[CaseResult], title: str, meta: list[str]) -> str:
    n = len(results)
    lines = [
        f"# {title}",
        "",
        *meta,
        "",
        "| " + " | ".join(COLUMNS) + " |",
        "|" + " --- |" * len(COLUMNS),
        *[to_row(r) for r in results],
        "",
        f"**Valid:** {sum(r.valid for r in results)}/{n}  ",
        f"**Critical OK:** {sum(r.critical_ok for r in results)}/{n}  ",
        f"**Mislabeled commands:** {sum(r.mislabeled for r in results)}  ",
        f"**Mean seconds per case:** {sum(r.seconds for r in results) / n:.1f}",
        "",
    ]
    failures = [f"- `{r.id}`: {r.error.replace(chr(10), ' ')[:500]}" for r in results if r.error]
    if failures:
        lines += ["## Failures", "", *failures, ""]
    return "\n".join(lines)


async def main() -> None:
    settings = Settings()
    is_anthropic = settings.provider == "anthropic"
    model = settings.anthropic_model if is_anthropic else settings.ollama_model
    results: list[CaseResult] = []

    async with make_http_client() as http:
        backend = build_backend(settings, http)
        for case in load_cases():
            print(f"running {case.id}...", file=sys.stderr)
            results.append(await run_case(case, backend))

    now = datetime.now()
    title = f"Eval run: {settings.provider} / {model} / {now:%Y-%m-%d %H:%M}"
    report = to_markdown(results, title, run_metadata(settings, model))
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    slug = f"{settings.provider}-{model.replace(':', '-')}"
    out = RESULTS_DIR / f"{now:%Y-%m-%d-%H%M}-{slug}.md"
    out.write_text(report)
    print(report)
    print(f"Saved to {out.relative_to(ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    asyncio.run(main())
