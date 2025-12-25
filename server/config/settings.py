"""
IMDRS V2.0 Settings Configuration

This module defines the Settings class which loads and validates all configuration
parameters from environment variables. It uses Pydantic Settings for type-safe
configuration management with automatic environment variable parsing.

The settings are organized into logical groups:
- Application settings (name, environment, debug mode)
- API settings (host, port, versioning)
- Database settings (PostgreSQL connection parameters)
- Redis settings (caching and session storage)
- Elasticsearch settings (full-text search)
- Security settings (JWT tokens, CORS)
- External API settings (data sources)
- ML model settings (NLP, forecasting)
- Scraping settings (rate limits, user agents)
- Email settings (SMTP configuration)
"""

from functools import lru_cache
from typing import Any, List, Optional

from pydantic import AnyHttpUrl, EmailStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    This class provides a centralized, type-safe configuration management system.
    All values are loaded from environment variables and validated at startup.

    Attributes:
        APP_NAME: The application display name
        APP_ENV: Current environment (development, staging, production)
        DEBUG: Enable debug mode (additional logging, error details)
        LOG_LEVEL: Logging verbosity level
    """

    # -------------------------------------------------------------------------
    # Model Configuration
    # -------------------------------------------------------------------------
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # -------------------------------------------------------------------------
    # Application Settings
    # -------------------------------------------------------------------------
    APP_NAME: str = "IMDRS"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # -------------------------------------------------------------------------
    # API Settings
    # -------------------------------------------------------------------------
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_VERSION: str = "v1"
    API_PREFIX: str = "/api/v1"

    # -------------------------------------------------------------------------
    # Security Settings
    # -------------------------------------------------------------------------
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS settings - list of allowed origins for cross-origin requests
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> List[str]:
        """
        Parse CORS origins from environment variable.

        Handles both comma-separated strings and list inputs.

        Args:
            value: The raw value from environment (string or list)

        Returns:
            List of origin URLs as strings
        """
        if isinstance(value, str):
            # Handle comma-separated string from environment variable
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    # -------------------------------------------------------------------------
    # Database Settings (PostgreSQL)
    # -------------------------------------------------------------------------
    DATABASE_URL: str = "postgresql+asyncpg://imdrs_user:imdrs_password@localhost:5432/imdrs_db"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "imdrs_db"
    DB_USER: str = "imdrs_user"
    DB_PASSWORD: str = "imdrs_password"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_ECHO: bool = False  # Set to True to log all SQL queries

    @model_validator(mode="after")
    def build_database_url(self) -> "Settings":
        """
        Construct the database URL from individual components if not provided.

        This validator runs after all fields are populated and builds the
        DATABASE_URL from individual components if it's set to the default value.

        Returns:
            The settings instance with updated DATABASE_URL
        """
        if self.DATABASE_URL == "postgresql+asyncpg://imdrs_user:imdrs_password@localhost:5432/imdrs_db":
            self.DATABASE_URL = (
                f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}"
                f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
            )
        return self

    # -------------------------------------------------------------------------
    # Redis Settings
    # -------------------------------------------------------------------------
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    REDIS_CACHE_TTL: int = 3600  # Default cache TTL in seconds (1 hour)

    # -------------------------------------------------------------------------
    # Elasticsearch Settings
    # -------------------------------------------------------------------------
    ELASTICSEARCH_URL: str = "http://localhost:9200"
    ELASTICSEARCH_INDEX_PREFIX: str = "imdrs"
    ELASTICSEARCH_USERNAME: Optional[str] = None
    ELASTICSEARCH_PASSWORD: Optional[str] = None
    ELASTICSEARCH_TIMEOUT: int = 30

    # -------------------------------------------------------------------------
    # External API Keys - Data Sources
    # -------------------------------------------------------------------------
    # Job Market APIs
    LINKEDIN_CLIENT_ID: Optional[str] = None
    LINKEDIN_CLIENT_SECRET: Optional[str] = None
    INDEED_API_KEY: Optional[str] = None

    # Academic Repository APIs
    CROSSREF_MAILTO: str = "your-email@example.com"
    ARXIV_API_RATE_LIMIT: float = 3.0  # Requests per second

    # Patent APIs
    USPTO_API_KEY: Optional[str] = None
    ESPACENET_CONSUMER_KEY: Optional[str] = None

    # News APIs
    NEWS_API_KEY: Optional[str] = None
    BING_NEWS_API_KEY: Optional[str] = None

    # -------------------------------------------------------------------------
    # ML Model Settings
    # -------------------------------------------------------------------------
    # OpenAI for embeddings (optional fallback)
    OPENAI_API_KEY: Optional[str] = None

    # Hugging Face for NLP models
    HUGGINGFACE_API_KEY: Optional[str] = None

    # Model configuration
    MODEL_CACHE_DIR: str = "./models"
    SPACY_MODEL: str = "en_core_web_lg"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384  # Dimension of embedding vectors

    # -------------------------------------------------------------------------
    # Scraping Settings
    # -------------------------------------------------------------------------
    SCRAPER_RATE_LIMIT: float = 2.0  # Seconds between requests
    SCRAPER_RESPECT_ROBOTS_TXT: bool = True
    SCRAPER_USER_AGENT: str = "IMDRS-Bot/2.0 (+https://imdrs.com/bot)"
    SCRAPER_MAX_CONCURRENT: int = 5
    SCRAPER_TIMEOUT: int = 30  # Request timeout in seconds
    SCRAPER_MAX_RETRIES: int = 3

    # -------------------------------------------------------------------------
    # Email Settings (SMTP)
    # -------------------------------------------------------------------------
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_TLS: bool = True
    EMAIL_FROM: str = "noreply@imdrs.com"
    EMAIL_FROM_NAME: str = "IMDRS System"

    # -------------------------------------------------------------------------
    # Monitoring & Observability
    # -------------------------------------------------------------------------
    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_ENABLED: bool = True
    PROMETHEUS_PORT: int = 9090

    # -------------------------------------------------------------------------
    # Rate Limiting
    # -------------------------------------------------------------------------
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 10

    # -------------------------------------------------------------------------
    # File Upload Settings
    # -------------------------------------------------------------------------
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10 MB
    ALLOWED_UPLOAD_EXTENSIONS: List[str] = [".pdf", ".docx", ".doc", ".txt"]
    UPLOAD_DIR: str = "./uploads"

    # -------------------------------------------------------------------------
    # Pagination Defaults
    # -------------------------------------------------------------------------
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    This function returns a cached Settings instance, ensuring that environment
    variables are only parsed once during application startup. Using lru_cache
    prevents repeated file I/O and environment variable parsing.

    Returns:
        Settings: The application settings instance

    Example:
        >>> settings = get_settings()
        >>> print(settings.APP_NAME)
        'IMDRS'
    """
    return Settings()


# =============================================================================
# Environment-specific Settings Factories
# =============================================================================

def get_development_settings() -> Settings:
    """
    Get settings configured for development environment.

    Enables debug mode and verbose logging for local development.

    Returns:
        Settings configured for development
    """
    return Settings(
        APP_ENV="development",
        DEBUG=True,
        LOG_LEVEL="DEBUG",
        DB_ECHO=True,
    )


def get_testing_settings() -> Settings:
    """
    Get settings configured for testing environment.

    Uses test database and disables external service connections.

    Returns:
        Settings configured for testing
    """
    return Settings(
        APP_ENV="testing",
        DEBUG=True,
        LOG_LEVEL="DEBUG",
        DATABASE_URL="postgresql+asyncpg://test_user:test_pass@localhost:5432/imdrs_test",
        REDIS_DB=15,  # Use separate Redis database for tests
    )


def get_production_settings() -> Settings:
    """
    Get settings configured for production environment.

    Disables debug mode and enables security features.

    Returns:
        Settings configured for production

    Raises:
        ValueError: If SECRET_KEY is not properly configured
    """
    settings = Settings(
        APP_ENV="production",
        DEBUG=False,
        LOG_LEVEL="WARNING",
        DB_ECHO=False,
    )

    # Validate critical production settings
    if settings.SECRET_KEY == "your-super-secret-key-change-in-production":
        raise ValueError(
            "SECRET_KEY must be changed from default value in production! "
            "Generate a secure key with: openssl rand -hex 32"
        )

    return settings
