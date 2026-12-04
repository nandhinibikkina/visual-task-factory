"""Application configuration and environment management."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from pydantic import BaseModel

APP_DIR = Path(__file__).resolve().parent
BASE_DIR = APP_DIR.parent
ROOT_DIR = BASE_DIR.parent

# Load .env files in priority order (root, backend, backend/app)
for env_candidate in (ROOT_DIR / ".env", BASE_DIR / ".env", APP_DIR / ".env"):
    if env_candidate.exists():
        load_dotenv(env_candidate, override=False)


def _resolve_storage_dir() -> Path:
    raw = os.getenv("STORAGE_DIR", "").strip()
    if not raw:
        return (BASE_DIR / "storage").resolve()
    p = Path(raw)
    return p.resolve() if p.is_absolute() else (BASE_DIR / p).resolve()


def _resolve_database_url(storage_dir: Path) -> str:
    raw = os.getenv("DATABASE_URL", "").strip()
    if not raw:
        return f"sqlite:///{(storage_dir / 'visual_task_factory.db').as_posix()}"
    if raw.startswith("sqlite:///./"):
        rel = raw[len("sqlite:///./"):]
        return f"sqlite:///{(BASE_DIR / rel).resolve().as_posix()}"
    return raw


_STORAGE_DIR = _resolve_storage_dir()


class Settings(BaseModel):
    app_name: str = "Visual Task Factory"
    app_version: str = "1.0.0"
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    default_ai_provider: str = os.getenv("DEFAULT_AI_PROVIDER", "gemini")
    default_gemini_model: str = os.getenv("DEFAULT_GEMINI_MODEL", "gemini-2.5-flash")
    storage_dir: Path = _STORAGE_DIR
    database_url: str = _resolve_database_url(_STORAGE_DIR)
    cors_origins: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]
    numerical_tolerance_pct: float = float(os.getenv("NUMERICAL_TOLERANCE_PCT", "2.0"))
    ai_timeout_seconds: float = float(os.getenv("AI_TIMEOUT_SECONDS", "30.0"))
    max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))

    @property
    def generated_dir(self) -> Path:
        return self.storage_dir / "generated"

    @property
    def uploaded_dir(self) -> Path:
        return self.storage_dir / "uploaded"

    def ensure_directories(self) -> None:
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.generated_dir.mkdir(parents=True, exist_ok=True)
        self.uploaded_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
