from functools import lru_cache
from urllib.parse import urlparse

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env files.

    The backend can be started from either the repository root or the backend
    directory, so both `.env` and `../.env` are checked. Secrets are represented
    with `SecretStr` to avoid accidental plain-text repr/log output.
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(alias="PROJECT_NAME")
    environment: str = Field(alias="ENVIRONMENT")
    log_level: str = Field(alias="LOG_LEVEL")
    cors_origins: str = Field(alias="CORS_ORIGINS")

    database_url: SecretStr = Field(alias="DATABASE_URL")
    redis_url: SecretStr = Field(alias="REDIS_URL")
    market_data_cache_ttl_seconds: int = Field(default=60, alias="MARKET_DATA_CACHE_TTL_SECONDS")
    news_cache_ttl_seconds: int = Field(default=300, alias="NEWS_CACHE_TTL_SECONDS")
    announcement_cache_ttl_seconds: int = Field(default=300, alias="ANNOUNCEMENT_CACHE_TTL_SECONDS")
    announcement_lookback_days: int = Field(default=90, alias="ANNOUNCEMENT_LOOKBACK_DAYS")

    llm_base_url: str = Field(default="https://api.openai.com/v1", alias="LLM_BASE_URL")
    llm_api_key: SecretStr | None = Field(default=None, alias="LLM_API_KEY")
    llm_model: str | None = Field(default=None, alias="LLM_MODEL")
    llm_timeout_seconds: float = Field(default=30.0, alias="LLM_TIMEOUT_SECONDS")

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        return value.upper()

    @model_validator(mode="after")
    def validate_network_security(self) -> "Settings":
        parsed_llm_url = urlparse(self.llm_base_url)
        if parsed_llm_url.scheme not in {"http", "https"} or not parsed_llm_url.netloc:
            raise ValueError("LLM_BASE_URL must be an absolute HTTP(S) URL")

        has_llm_key = bool(self.llm_api_key and self.llm_api_key.get_secret_value().strip())
        localhost_names = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
        if (
            has_llm_key
            and parsed_llm_url.scheme != "https"
            and parsed_llm_url.hostname not in localhost_names
        ):
            raise ValueError("LLM_BASE_URL must use HTTPS when LLM_API_KEY is configured")

        if "*" in self.cors_origin_list and self.environment.lower() != "development":
            raise ValueError("Wildcard CORS origins are only allowed in development")

        return self

    @property
    def cors_origin_list(self) -> list[str]:
        """Return CORS origins as a normalized list for FastAPI middleware."""

        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def database_dsn(self) -> str:
        """Return the plain database DSN only where a driver requires it."""

        return self.database_url.get_secret_value()

    @property
    def redis_dsn(self) -> str:
        """Return the plain Redis DSN only where a driver requires it."""

        return self.redis_url.get_secret_value()


@lru_cache
def get_settings() -> Settings:
    """Load settings once per process."""

    return Settings()
