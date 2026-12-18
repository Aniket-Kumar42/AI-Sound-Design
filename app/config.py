"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    return int(value.strip())


def _parse_origins(value: str | None) -> list[str]:
    if not value or not value.strip():
        return ["http://127.0.0.1:5001", "http://localhost:5001"]
    return [origin.strip() for origin in value.split(",") if origin.strip()]


@dataclass(frozen=True)
class Config:
    """Centralized application settings."""

    SECRET_KEY: str
    DEBUG: bool
    HOST: str
    PORT: int
    ELEVENLABS_API_KEY: str
    ELEVENLABS_BASE_URL: str
    OUTPUT_DIR: Path
    IMAGES_DIR: Path
    REQUEST_TIMEOUT: int
    CORS_ORIGINS: list[str]

    @classmethod
    def from_env(cls, env_file: Path | None = None) -> "Config":
        """Load configuration from `.env` and process environment."""
        load_dotenv(env_file or (BASE_DIR / ".env"), override=False)

        raw_output_dir = os.getenv("OUTPUT_DIR", "outputs").strip() or "outputs"
        output_path = Path(raw_output_dir)
        if not output_path.is_absolute():
            output_path = BASE_DIR / output_path

        return cls(
            SECRET_KEY=os.getenv("FLASK_SECRET_KEY", "dev-only-change-me"),
            DEBUG=_parse_bool(os.getenv("FLASK_DEBUG"), default=False),
            HOST=os.getenv("HOST", "127.0.0.1").strip() or "127.0.0.1",
            PORT=_parse_int(os.getenv("PORT"), default=5001),
            ELEVENLABS_API_KEY=os.getenv("ELEVENLABS_API_KEY", "").strip(),
            ELEVENLABS_BASE_URL=(
                os.getenv("ELEVENLABS_BASE_URL", "https://api.elevenlabs.io/v1")
                .strip()
                .rstrip("/")
            ),
            OUTPUT_DIR=output_path,
            IMAGES_DIR=BASE_DIR / "images",
            REQUEST_TIMEOUT=_parse_int(os.getenv("REQUEST_TIMEOUT"), default=30),
            CORS_ORIGINS=_parse_origins(os.getenv("CORS_ORIGINS")),
        )
