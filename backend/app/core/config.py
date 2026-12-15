from typing import List, Union
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator

class Settings(BaseSettings):
    PROJECT_NAME: str = "FinWise AI"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    
    SECRET_KEY: str = "supersecretfinwisekey2026_change_in_production_987654321"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database Configuration
    POSTGRES_SERVER: str = "db"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "finwise"
    POSTGRES_PASSWORD: str = "finwise_secret"
    POSTGRES_DB: str = "finwise_db"
    DATABASE_URL: str = ""

    # CORS
    BACKEND_CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    # Localization Defaults
    DEFAULT_CURRENCY: str = "INR"
    DEFAULT_LOCALE: str = "en_IN"
    DEFAULT_TIMEZONE: str = "Asia/Kolkata"

    # Rate Limiting (auth endpoints — brute force / credential stuffing protection)
    AUTH_RATE_LIMIT: str = "5/minute"
    REFRESH_RATE_LIMIT: str = "20/minute"

    # Password Reset & Email Configuration
    FRONTEND_URL: str = "http://localhost:5173"
    RESET_TOKEN_EXPIRE_MINUTES: int = 15
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAILS_FROM_EMAIL: str = "noreply@finwise.ai"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    def get_database_url(self) -> str:
        if self.DATABASE_URL:
            url = self.DATABASE_URL.strip()
            if url.startswith(("postgres://", "postgresql://")):
                url = "postgresql+asyncpg://" + url.split("://", 1)[1]
            if url.startswith("postgresql+asyncpg://"):
                from sqlalchemy.engine import make_url
                parsed = make_url(url)
                if "sslmode" in parsed.query:
                    mode = parsed.query["sslmode"]
                    parsed = parsed.difference_update_query(["sslmode"]).update_query_dict({"ssl": mode})
                return parsed.render_as_string(hide_password=False)
            return url
        from sqlalchemy.engine import URL
        return URL.create("postgresql+asyncpg", username=self.POSTGRES_USER,
                          password=self.POSTGRES_PASSWORD, host=self.POSTGRES_SERVER,
                          port=self.POSTGRES_PORT, database=self.POSTGRES_DB).render_as_string(hide_password=False)

    def validate_production_secrets(self):
        """
        Validates secret configuration in production environment.
        Fails fast if production uses default or insecure SECRET_KEY.
        """
        if self.ENVIRONMENT.lower() == "production":
            insecure_defaults = [
                "supersecretfinwisekey2026_change_in_production_987654321",
                "dev-secret",
                "change_this_secret",
                "secret",
                "password"
            ]
            if not self.SECRET_KEY or self.SECRET_KEY in insecure_defaults or len(self.SECRET_KEY) < 32:
                raise ValueError(
                    "[FATAL SECURITY ERROR] Production environment requires a strong, non-default SECRET_KEY "
                    "with at least 32 characters. Please configure SECRET_KEY in your environment or .env file."
                )

settings = Settings()
