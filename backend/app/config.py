"""Application configuration and environment management."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

# Load .env from root or backend directory if present
for env_candidate in (ROOT_DIR / ".env", BASE_DIR / ".env"):
    if env_candidate.exists():
        load_dotenv(env_candidate)


class Settings(BaseModel):
    app_name: str = "Visual Task Factory"
    app_version: str = "1.0.0"
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
    default_ai_provider: str = os.getenv("DEFAULT_AI_PROVIDER", "gemini")
    default_gemini_model: str = os.getenv("DEFAULT_GEMINI_MODEL", "gemini-2.5-flash")
    storage_dir: Path = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage"))).resolve()
    database_url: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'storage' / 'visual_task_factory.db').as_posix()}",
    )
    cors_origins: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]
    numerical_tolerance_pct: float = float(os.getenv("NUMERICAL_TOLERANCE_PCT", "2.0"))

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
