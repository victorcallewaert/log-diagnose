"""Ollama client that turns raw logs into a validated Diagnosis."""

import httpx
from pydantic import ValidationError

from log_diagnose.schemas import Diagnosis

OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:3b"

SYSTEM_PROMPT = (
    "You are a senior Linux SRE. Analyze the log excerpt and return a diagnosis "
    "as JSON matching the provided schema. Every finding must quote at least one "
    "log line verbatim in 'evidence'. Never invent log lines."
)


class DiagnosisError(Exception):
    """Raised when the model cannot produce a valid Diagnosis."""


def make_http_client(base_url: str = OLLAMA_URL) -> httpx.AsyncClient:
    """Build an HTTP client with explicit timeouts and connection retries."""
    return httpx.AsyncClient(
        base_url=base_url,
        timeout=httpx.Timeout(120.0, connect=5.0),
        transport=httpx.AsyncHTTPTransport(retries=2),
    )


class OllamaClient:
    """Asks a local Ollama model for a schema-constrained diagnosis."""

    def __init__(self, http: httpx.AsyncClient, model: str = DEFAULT_MODEL) -> None:
        self._http = http
        self._model = model

    async def diagnose(self, log_text: str) -> Diagnosis:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": log_text},
        ]

        content = await self._chat(messages)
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

        content = await self._chat(messages)
        try:
            return Diagnosis.model_validate_json(content)
        except ValidationError as exc:
            raise DiagnosisError(f"Model output still invalid after retry: {exc}") from exc

    async def _chat(self, messages: list[dict[str, str]]) -> str:
        response = await self._http.post(
            "/api/chat",
            json={
                "model": self._model,
                "messages": messages,
                "format": Diagnosis.model_json_schema(),
                "stream": False,
                "options": {"temperature": 0},
            },
        )
        response.raise_for_status()
        content: str = response.json()["message"]["content"]
        return content
