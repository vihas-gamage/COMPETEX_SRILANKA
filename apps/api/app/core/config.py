from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development")
    app_name: str = Field(default="COMPETEX Sri Lanka")
    app_url: str = Field(default="http://localhost:3000")
    api_url: str = Field(default="http://localhost:8000")
    allow_fixtures: bool = Field(default=False)
    default_timezone: str = Field(default="Asia/Colombo")

    database_url: str = Field(default="sqlite+aiosqlite:///./data/competex.db")
    redis_url: str = Field(default="redis://localhost:6379/0")

    secret_key: str = Field(default="dev-competex-secret-key-change-in-production-min-32-chars")
    session_cookie_name: str = Field(default="competex_session")
    session_max_age_seconds: int = Field(default=1209600)
    csrf_cookie_name: str = Field(default="competex_csrf")
    cors_origins: str = Field(default="http://localhost:3000,http://127.0.0.1:3000")

    google_client_id: str = Field(default="")
    google_client_secret: str = Field(default="")
    google_redirect_uri: str = Field(default="http://localhost:8000/api/v1/auth/google/callback")

    ai_provider: str = Field(default="anthropic")
    anthropic_api_key: str = Field(default="")
    anthropic_model: str = Field(default="claude-3-5-sonnet-20241022")
    openai_api_key: str = Field(default="")

    search_provider: str = Field(default="disabled")
    brave_search_api_key: str = Field(default="")

    email_provider: str = Field(default="smtp")
    smtp_host: str = Field(default="localhost")
    smtp_port: int = Field(default=1025)
    smtp_user: str = Field(default="")
    smtp_password: str = Field(default="")
    email_from: str = Field(default="COMPETEX Sri Lanka <alerts@competex.lk>")
    resend_api_key: str = Field(default="")

    upload_dir: str = Field(default="./uploads")
    max_image_upload_mb: int = Field(default=5)
    max_doc_upload_mb: int = Field(default=10)
    log_level: str = Field(default="INFO")

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @property
    def fixtures_allowed(self) -> bool:
        """Hard guard: fixtures are NEVER allowed in production builds or runtime."""
        if self.is_production:
            return False
        return self.allow_fixtures

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
