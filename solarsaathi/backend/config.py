"""Central configuration for SolarSaathi 2.1 FastAPI backend (with stdlib .env loader)."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _load_dotenv(env_path: Path) -> None:
    """Load simple KEY=VALUE lines from .env without overriding real environment variables."""
    if not env_path.exists():
        return
    try:
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except OSError:
        pass


_load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "statement_5"
MODEL_DIR = PROJECT_ROOT / "models"
ARTIFACT_DIR = PROJECT_ROOT / "artifacts"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
DB_PATH = Path(os.getenv("SOLARSAATHI_DB_PATH", str(PROJECT_ROOT / "solarsaathi" / "solarsaathi_mvp.db")))

CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "SOLARSAATHI_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
    ).split(",")
    if o.strip()
]

ADMIN_TOKEN = os.getenv("SOLARSAATHI_ADMIN_TOKEN", "").strip()
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "").strip()
ADMIN_EMAILS = {
    e.strip().lower()
    for e in os.getenv("SOLARSAATHI_ADMIN_EMAILS", "").split(",")
    if e.strip()
}
ANALYST_EMAILS = {
    e.strip().lower()
    for e in os.getenv("SOLARSAATHI_ANALYST_EMAILS", "").split(",")
    if e.strip()
}
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "").strip().rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2").strip()
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "180"))
MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_MB", "10"))
MAX_CSV_ROWS = int(os.getenv("MAX_CSV_ROWS", "10000"))
MAX_CSV_COLS = int(os.getenv("MAX_CSV_COLS", "40"))
ALLOW_GUEST_MODE = os.getenv("SOLARSAATHI_ALLOW_GUEST_MODE", "false").strip().lower() in {"1", "true", "yes"}
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

APP_NAME = "SolarSaathi 2.1 API"
APP_VERSION = "2.1.0"
LAST_VERIFIED_DATE = "2026-12-21"
ROOF_SQFT_PER_KW = 100.0  # Fallback only when mnre_rooftop_area_rule policy is absent
