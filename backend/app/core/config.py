"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime settings.

    Every value can be overridden with an environment variable of the same
    name (case-insensitive) or via a ``.env`` file at the repository root.
    """

    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EduFlow AI"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    secret_key: str = "dev-only-insecure-secret-change-me"
    access_token_expire_minutes: int = 60
    jwt_algorithm: str = "HS256"

    database_url: str = f"sqlite:///{(REPO_ROOT / 'eduflow.db').as_posix()}"
    redis_url: str = "redis://localhost:6379/0"

    data_dir: Path = REPO_ROOT / "data"
    model_dir: Path = REPO_ROOT / "ml" / "models"
    report_dir: Path = REPO_ROOT / "data" / "reports"

    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimension: int = 384

    rate_limit_per_minute: int = 120
    cors_origins: list[str] = ["http://localhost:3000"]

    seed_demo_users: bool = True
    log_level: str = "INFO"

    @field_validator("data_dir", "model_dir", "report_dir", mode="after")
    @classmethod
    def _resolve_dir(cls, value: Path) -> Path:
        return value if value.is_absolute() else (REPO_ROOT / value).resolve()

    @property
    def bronze_dir(self) -> Path:
        return self.data_dir / "bronze"

    @property
    def silver_dir(self) -> Path:
        return self.data_dir / "silver"

    @property
    def gold_dir(self) -> Path:
        return self.data_dir / "gold"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.openai_api_key)

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
