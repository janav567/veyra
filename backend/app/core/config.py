import os
from dotenv import load_dotenv

from app.utils.paths import BACKEND_DIR, PROJECT_ROOT, resolve_database_url

load_dotenv(BACKEND_DIR / ".env")
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _parse_origins(raw: str) -> list[str]:
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


class Settings:
    """Application settings loaded from environment variables.

    Future external API keys (Clothsy AI, Vision AI) are optional placeholders
    and are never required for the application to start.
    """

    app_name: str = os.getenv("APP_NAME", "VEYRA API")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    environment: str = os.getenv("ENVIRONMENT", "development")
    api_prefix: str = os.getenv("API_PREFIX", "/api")
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

    database_url: str = resolve_database_url(os.getenv("DATABASE_URL"))
    cors_origins: list[str] = _parse_origins(
        os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    )

    # Gemini vision API (server-side only; manual entry fallback when unset)
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY") or None
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    gemini_api_base_url: str = os.getenv(
        "GEMINI_API_BASE_URL", "https://generativelanguage.googleapis.com/v1beta"
    )
    gemini_timeout_seconds: float = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "20"))
    max_upload_image_bytes: int = 4 * 1024 * 1024

    # Clothsy AI virtual try-on (server-side only — never expose to frontend)
    clothsy_api_key: str | None = os.getenv("CLOTHSY_API_KEY") or None
    clothsy_api_base_url: str = os.getenv(
        "CLOTHSY_API_BASE_URL", "https://api.clothsyai.fabricvton.com/api/v1"
    )
    clothsy_poll_interval_seconds: float = float(
        os.getenv("CLOTHSY_POLL_INTERVAL_SECONDS", "2.5")
    )
    clothsy_poll_timeout_seconds: float = float(
        os.getenv("CLOTHSY_POLL_TIMEOUT_SECONDS", "90")
    )
    mock_tryon: bool = os.getenv("MOCK_TRYON", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    tryon_daily_limit: int = int(os.getenv("TRYON_DAILY_LIMIT", "20"))
    tryon_visitor_daily_limit: int = int(os.getenv("TRYON_VISITOR_DAILY_LIMIT", "5"))
    tryon_storage_dir: str = os.getenv("TRYON_STORAGE_DIR", "./data/try_on")

    # Future server-side integrations (optional placeholders — do not expose to frontend)
    vision_api_key: str | None = os.getenv("VISION_API_KEY") or None
    vision_api_base_url: str = os.getenv(
        "VISION_API_BASE_URL", "https://api.example.com/vision"
    )


settings = Settings()
