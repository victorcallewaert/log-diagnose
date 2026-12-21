"""Runtime settings, read from environment variables and an optional .env file."""

from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All configuration lives here. Nothing is hardcoded elsewhere."""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="LOGDIAG_", extra="ignore")

    provider: Literal["ollama", "anthropic"] = "ollama"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    anthropic_model: str = "claude-haiku-5-5"
    anthropic_max_tokens: int = Field(default=2048, ge=256, le=8192)
    anthropic_api_key: SecretStr | None = Field(default=None, validation_alias="ANTHROPIC_API_KEY")
