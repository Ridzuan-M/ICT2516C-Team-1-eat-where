"""Application configuration loaded from environment variables (SR-10).

Secrets are never hardcoded — they come from the .env file at runtime.
"""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ---- MySQL (persistence tier) ----
    MYSQL_USER: str = "eatwhere_app"
    MYSQL_PASSWORD: str = ""
    MYSQL_HOST: str = "db"
    MYSQL_PORT: int = 3306
    MYSQL_DATABASE: str = "eatwhere"

    # ---- Redis (session & cache tier) ----
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""

    # ---- JWT (SR-02) ----
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # ---- App ----
    ENVIRONMENT: str = "development"
    ALLOWED_ORIGINS: str = "https://localhost"

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def _secret_must_be_strong(cls, v: str) -> str:
        """Fail fast on a missing/weak signing key (SR-02, SR-10)."""
        if len(v) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must be set and at least 32 characters "
                "(generate with: openssl rand -hex 32)."
            )
        return v

    @field_validator("MYSQL_PASSWORD", "REDIS_PASSWORD")
    @classmethod
    def _password_must_be_set(cls, v: str, info) -> str:
        """Fail fast rather than run with a blank DB/Redis password (SR-10)."""
        if not v:
            raise ValueError(f"{info.field_name} must be set (no empty default).")
        return v

    @property
    def database_url(self) -> str:
        """SQLAlchemy connection URL for the least-privilege app user."""
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
        )


settings = Settings()
