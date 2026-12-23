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

    # Future server-side integrations (optional placeholders — do not expose to frontend)
    clothsy_api_key: str | None = os.getenv("CLOTHSY_API_KEY") or None
    clothsy_api_base_url: str = os.getenv(
        "CLOTHSY_API_BASE_URL", "https://api.example.com/clothsy"
    )
    vision_api_key: str | None = os.getenv("VISION_API_KEY") or None
    vision_api_base_url: str = os.getenv(
        "VISION_API_BASE_URL", "https://api.example.com/vision"
    )


settings = Settings()
