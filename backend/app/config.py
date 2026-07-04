"""Sentrix v2 — Application configuration via pydantic-settings.

Loads environment variables from a .env file and provides typed,
validated access to every setting the platform needs.
"""

from __future__ import annotations

import secrets

import logging
from functools import lru_cache
from typing import Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("sentrix.config")


class Settings(BaseSettings):
    """Central configuration for the Sentrix v2 platform.

    Values are loaded from environment variables **and** a ``.env`` file
    located in the project root.  Every setting has a sensible default so
    the application can start in *development* mode out-of-the-box.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────────────────────────
    APP_NAME: str = "Sentrix"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = ""  # MUST be set via environment variable
    API_VERSION: str = "v2"

    # ── Database ─────────────────────────────────────────────────────────
    DATABASE_URL: str = ""  # Set via environment variable for production
    SQLITE_FALLBACK: bool = True
    SQLITE_URL: str = "sqlite+aiosqlite:///./sentrix_v2.db"

    # ── Redis ────────────────────────────────────────────────────────────
    REDIS_URL: Optional[str] = None

    # ── JWT Authentication ───────────────────────────────────────────────
    JWT_SECRET: str = ""  # MUST be set via environment variable
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24 hours

    # ── Encryption ───────────────────────────────────────────────────────
    FERNET_KEY: Optional[str] = None

    # ── External APIs ────────────────────────────────────────────────────
    OPENWEATHER_API_KEY: Optional[str] = None

    # Twilio
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_PHONE_NUMBER: Optional[str] = None

    # Supabase
    SUPABASE_URL: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None

    # ── CORS ─────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # ── Validators ───────────────────────────────────────────────────────

    @field_validator("JWT_EXPIRE_MINUTES", mode="before")
    @classmethod
    def _validate_jwt_expire(cls, v: object) -> int:
        """Ensure JWT expiry is a positive integer."""
        val = int(v)  # type: ignore[arg-type]
        if val <= 0:
            raise ValueError("JWT_EXPIRE_MINUTES must be a positive integer")
        return val

    @field_validator("APP_ENV", mode="before")
    @classmethod
    def _validate_app_env(cls, v: object) -> str:
        """Only allow known environment names."""
        allowed = {"development", "staging", "production", "testing"}
        val = str(v).lower().strip()
        if val not in allowed:
            raise ValueError(
                f"APP_ENV must be one of {allowed}, got '{val}'"
            )
        return val

    # ── Computed helpers ─────────────────────────────────────────────────

    @property
    def is_production(self) -> bool:
        """Return *True* when the app is running in production mode."""
        return self.APP_ENV.lower() == "production"

    @property
    def database_url_resolved(self) -> str:
        """Return the effective database URL.

        When ``SQLITE_FALLBACK`` is *True* the lighter SQLite URL is
        returned; otherwise the full PostgreSQL DSN is used.
        """
        if self.SQLITE_FALLBACK:
            logger.info("Using SQLite fallback database: %s", self.SQLITE_URL)
            return self.SQLITE_URL
        logger.info("Using PostgreSQL database")
        return self.DATABASE_URL

    @property
    def allowed_origins_list(self) -> list[str]:
        """Parse the comma-separated ALLOWED_ORIGINS into a Python list."""
        return [
            origin.strip()
            for origin in self.ALLOWED_ORIGINS.split(",")
            if origin.strip()
        ]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached :class:`Settings` singleton.

    Using ``lru_cache`` ensures the ``.env`` file is read only once and
    the same ``Settings`` object is reused across the whole application.
    """
    settings = Settings()

    # ── Security: Auto-generate secrets if not set (dev only) ────────
    if not settings.SECRET_KEY:
        if settings.is_production:
            raise ValueError(
                "CRITICAL: SECRET_KEY must be set in production! "
                "Generate one with: python -c 'import secrets; print(secrets.token_urlsafe(64))'"
            )
        settings.SECRET_KEY = secrets.token_urlsafe(32)
        logger.warning("⚠️  SECRET_KEY not set — auto-generated for development")

    if not settings.JWT_SECRET:
        if settings.is_production:
            raise ValueError(
                "CRITICAL: JWT_SECRET must be set in production! "
                "Generate one with: python -c 'import secrets; print(secrets.token_urlsafe(64))'"
            )
        settings.JWT_SECRET = secrets.token_urlsafe(32)
        logger.warning("⚠️  JWT_SECRET not set — auto-generated for development")

    logger.info(
        "Settings loaded — app=%s  env=%s  debug=%s",
        settings.APP_NAME,
        settings.APP_ENV,
        settings.DEBUG,
    )
    return settings
