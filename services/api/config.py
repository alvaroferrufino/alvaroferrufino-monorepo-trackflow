"""Load local API settings without requiring a dotenv runtime dependency."""

import os
from pathlib import Path


def load_local_env() -> None:
    """Load repository .env and API .env.local without overriding process env."""
    api_dir = Path(__file__).resolve().parent
    env_files = (api_dir.parent.parent / ".env", api_dir / ".env.local")
    for env_file in env_files:
        if not env_file.is_file():
            continue
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].lstrip()
            key, separator, value = line.partition("=")
            key = key.strip()
            if not separator or not key or not key.replace("_", "").isalnum():
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            os.environ.setdefault(key, value)


load_local_env()
TELEMETRY_ENDPOINT = os.environ.get("TELEMETRY_ENDPOINT", "")
