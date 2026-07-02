"""Application configuration loaded from environment variables.

Uses :mod:`pydantic_settings` to hydrate a strongly typed settings object
from the process environment and/or a ``.env`` file.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly typed application settings.

    Attributes:
        APP_ENV: Deployment environment name.
        APP_VERSION: Semantic version string of the running service.
        LOG_LEVEL: Minimum log level.
        DATABASE_URL: Async SQLAlchemy database URL.
        DATABASE_URL_SYNC: Sync database URL (migrations, tooling).
        REDIS_URL: Redis connection URL.
        JWT_SECRET: Secret used to sign JWTs.
        API_KEY_SALT: Salt applied when hashing API keys.
        AUDIT_KEY: Secret used to sign audit log entries.
        POST_QUANTUM_ENABLED: Toggle for post-quantum crypto features.
        ML_KEM_LEVEL: ML-KEM security level (512, 768, or 1024).
        CORS_ORIGINS: Allowed CORS origins.
        RATE_LIMIT_PER_IP: Requests allowed per IP within the window.
        RATE_LIMIT_WINDOW: Rate limit window length in seconds.
    """

    # App
    APP_ENV: str = "development"
    APP_VERSION: str = "9.0.0"
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:pass@localhost:5432/tabiy"
    DATABASE_URL_SYNC: str = "postgresql://user:pass@localhost:5432/tabiy"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security
    JWT_SECRET: str = "change-me-in-production-min-32-chars"
    API_KEY_SALT: str = "change-me-too"
    AUDIT_KEY: str = "another-secret-key"

    # Crypto
    POST_QUANTUM_ENABLED: bool = False
    ML_KEM_LEVEL: int = 768

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Rate Limit
    RATE_LIMIT_PER_IP: int = 2
    RATE_LIMIT_WINDOW: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _split_cors_origins(cls, value: object) -> object:
        """Allow CORS origins to be provided as a comma-separated string.

        Args:
            value: Either a list already, or a comma-separated string from the
                environment.

        Returns:
            A list of origin strings when a string was provided, otherwise the
            value unchanged.
        """
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                return value  # Let pydantic parse JSON-style lists.
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return value

    @field_validator("ML_KEM_LEVEL")
    @classmethod
    def _validate_kem_level(cls, value: int) -> int:
        """Ensure the ML-KEM level is one of the supported values.

        Args:
            value: The requested security level.

        Returns:
            The validated level.

        Raises:
            ValueError: If the level is not 512, 768, or 1024.
        """
        if value not in (512, 768, 1024):
            raise ValueError("ML_KEM_LEVEL must be one of 512, 768, or 1024")
        return value

    @property
    def is_development(self) -> bool:
        """Return ``True`` when running in a development environment."""
        return self.APP_ENV.lower() in ("development", "dev", "local")


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance.

    Returns:
        The process-wide settings singleton.
    """
    return Settings()
