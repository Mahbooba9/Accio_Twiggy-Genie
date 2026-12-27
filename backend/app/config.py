from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Twiggy Genie API"
    env: str = "development"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'twiggy.db').as_posix()}"

    jwt_secret: str = "dev-only-insecure-secret-change-in-production-twiggy-genie-2026"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    high_value_threshold: int = 2000
    confirmation_ttl_seconds: int = 600
    order_simulator_enabled: bool = True
    order_simulator_interval_seconds: int = 20

    dataset_dir: str = str(PROJECT_ROOT / "data" / "twiggy_genie_v1")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_dataset_dir(self) -> Path:
        p = Path(self.dataset_dir)
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        return p


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

