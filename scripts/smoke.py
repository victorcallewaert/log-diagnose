"""Manual end-to-end check against the configured provider."""

import asyncio
import sys
from pathlib import Path

from log_diagnose.config import Settings
from log_diagnose.llm import build_backend, diagnose, make_http_client

DEFAULT_LOG = Path(__file__).resolve().parent.parent / "examples" / "logs" / "ext4-readonly.log"


async def main() -> None:
    log_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_LOG
    settings = Settings()
    async with make_http_client() as http:
        backend = build_backend(settings, http)
        diagnosis = await diagnose(backend, log_path.read_text())
    print(f"provider={settings.provider}")
    print(diagnosis.model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
