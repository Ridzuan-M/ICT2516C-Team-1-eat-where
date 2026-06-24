"""Application configuration loaded from environment variables (SR-10).

Secrets are never hardcoded — they come from the .env file at runtime.
"""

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

    @property
    def database_url(self) -> str:
        """SQLAlchemy connection URL for the least-privilege app user."""
        return (
            f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
        )


settings = Settings()
