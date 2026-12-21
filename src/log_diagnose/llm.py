"""Turn raw logs into a validated Diagnosis, whatever the model backend."""

from typing import Protocol

import httpx
from pydantic import ValidationError

from log_diagnose.backends import AnthropicBackend, Message, OllamaBackend
from log_diagnose.config import Settings
from log_diagnose.schemas import Diagnosis

SYSTEM_PROMPT = """\
You are a senior Linux SRE. Analyze the log excerpt and return a diagnosis as JSON \
matching the provided schema.

Rules:
- Report only real problems. Routine events are not findings: services that exit \
successfully and scheduled jobs that run normally. Rejected login attempts from the \
internet are background noise: at most one info finding, never critical.
- Use critical when a service is down, data is at risk, or a disk or filesystem is \
failing; warning when something is degraded but still working; info for noteworthy \
routine events.
- If nothing is wrong, return an empty findings list, say so in probable_cause, and \
suggest no commands.
- Every finding must quote at least one log line verbatim in 'evidence'. Never invent \
or edit log lines.
- Keep probable_cause to at most two sentences, based only on the evidence.
- Suggest at most five commands, read-only diagnostics first.
- Keep each command's purpose to one short sentence.
- Label each command: read_only if it only inspects the system, destructive if it \
changes anything.
"""


class DiagnosisError(Exception):
    """Raised when no valid Diagnosis can be produced."""


class ChatBackend(Protocol):
    """Anything that can answer a chat history with a JSON string."""

    async def chat(self, system: str, messages: list[Message]) -> str: ...


def make_http_client() -> httpx.AsyncClient:
    """Build an HTTP client with explicit timeouts and connection retries."""
    return httpx.AsyncClient(
        timeout=httpx.Timeout(120.0, connect=5.0),
        transport=httpx.AsyncHTTPTransport(retries=2),
    )


def build_backend(settings: Settings, http: httpx.AsyncClient) -> ChatBackend:
    """Pick the backend configured in the settings."""
    if settings.provider == "anthropic":
        if settings.anthropic_api_key is None:
            raise DiagnosisError("ANTHROPIC_API_KEY is not set")
        return AnthropicBackend(
            http,
            settings.anthropic_api_key.get_secret_value(),
            settings.anthropic_model,
            settings.anthropic_max_tokens,
        )
    return OllamaBackend(http, settings.ollama_url, settings.ollama_model)


async def diagnose(backend: ChatBackend, log_text: str) -> Diagnosis:
    """Ask the backend for a diagnosis, retrying once with the validation error."""
    messages: list[Message] = [{"role": "user", "content": log_text}]

    content = await backend.chat(SYSTEM_PROMPT, messages)
    try:
        return Diagnosis.model_validate_json(content)
    except ValidationError as exc:
        messages.append({"role": "assistant", "content": content})
        messages.append(
            {
                "role": "user",
                "content": f"Your JSON failed validation:\n{exc}\nReturn corrected JSON only.",
            }
        )

    content = await backend.chat(SYSTEM_PROMPT, messages)
    try:
        return Diagnosis.model_validate_json(content)
    except ValidationError as exc:
        raise DiagnosisError(f"Model output still invalid after retry: {exc}") from exc
