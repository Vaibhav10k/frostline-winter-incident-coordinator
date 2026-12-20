"""Configuration management for Frostline backend."""

from functools import lru_cache
from typing import Literal, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: Literal["local", "production"] = Field(
        default="local", description="Runtime environment"
    )
    debug: bool = Field(default=True, description="Enable debug mode")

    # AI Provider
    ai_provider: Literal["local-mock", "bedrock"] = Field(
        default="local-mock", description="AI provider to use"
    )
    duplicate_threshold: float = Field(
        default=0.85, ge=0.0, le=1.0, description="Similarity threshold for duplicate detection"
    )

    # AWS
    aws_region: str = Field(default="us-east-1", description="AWS region")
    dynamodb_endpoint: str | None = Field(
        default=None, description="DynamoDB endpoint URL for local development"
    )
    incidents_table: str = Field(default="frostline-incidents", description="Incidents table name")
    history_table: str = Field(default="frostline-status-history", description="Status history table name")

    # API
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    cors_origins: list[str] = Field(default=["http://localhost:5173"], description="Allowed CORS origins")

    # Logging
    log_level: str = Field(default="INFO", description="Log level")

    # SQLite demo DB path (env var FROSTLINE_DB_PATH); defaults to "frostline_local.db" in sqlite.py
    db_path: Optional[str] = Field(default=None, validation_alias="FROSTLINE_DB_PATH")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()