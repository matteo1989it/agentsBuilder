"""
Configuration management using Pydantic Settings.
All environment variables are validated and type-checked.
"""
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    ENVIRONMENT: str = Field(default="development", description="Environment: development, staging, production")
    API_HOST: str = Field(default="0.0.0.0", description="API host")
    API_PORT: int = Field(default=8000, description="API port")
    DEBUG: bool = Field(default=True, description="Debug mode")

    # Database - MongoDB
    MONGODB_URI: str = Field(..., description="MongoDB connection URI")
    MONGODB_DATABASE: str = Field(default="ai_agent_platform", description="MongoDB database name")

    # Database - ElasticSearch
    ELASTICSEARCH_URL: str = Field(..., description="ElasticSearch URL")

    # Database - Qdrant
    QDRANT_URL: str = Field(..., description="Qdrant vector database URL")

    # Database - MySQL (optional)
    MYSQL_HOST: Optional[str] = Field(default=None, description="MySQL host")
    MYSQL_PORT: int = Field(default=3306, description="MySQL port")
    MYSQL_DATABASE: Optional[str] = Field(default=None, description="MySQL database")
    MYSQL_USER: Optional[str] = Field(default=None, description="MySQL user")
    MYSQL_PASSWORD: Optional[str] = Field(default=None, description="MySQL password")

    # Authentication - LogTo
    LOGTO_ENDPOINT: str = Field(..., description="LogTo endpoint URL")
    LOGTO_APP_ID: Optional[str] = Field(default=None, description="LogTo application ID")
    # Optional expected audience (override if LogTo issues tokens with different aud)
    LOGTO_AUDIENCE: Optional[str] = Field(default=None, description="Expected audience (aud) value in JWTs")

    # Model Providers
    OPENAI_API_KEY: str = Field(..., description="OpenAI API key")
    ANTHROPIC_API_KEY: str = Field(..., description="Anthropic API key")
    OLLAMA_BASE_URL: str = Field(default="http://localhost:11434", description="Ollama base URL")

    # External APIs
    SOCIAL_ANALYTICS_API_URL: Optional[str] = Field(default=None, description="Existing social analytics API URL")
    SOCIAL_ANALYTICS_API_KEY: Optional[str] = Field(default=None, description="Social analytics API key")

    # Storage
    UPLOAD_DIR: str = Field(default="/app/uploads", description="Directory for file uploads")
    MAX_UPLOAD_SIZE_MB: int = Field(default=50, description="Maximum upload size in MB")

    # Security
    JWT_SECRET: str = Field(default="change-me-in-production", description="JWT secret key")
    ALLOWED_ORIGINS: str = Field(default="http://localhost:3000", description="CORS allowed origins (comma-separated)")

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = Field(default=60, description="Rate limit per minute per user")
    WEBSOCKET_MAX_CONNECTIONS: int = Field(default=100, description="Maximum WebSocket connections")

    # Session
    SESSION_TTL_HOURS: int = Field(default=24, description="Session variable TTL in hours")

    # Embedding Model
    EMBEDDING_MODEL: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        description="HuggingFace embedding model"
    )

    # LiteLLM Configuration
    USE_LITELLM: bool = Field(
        default=True,
        description="Use LiteLLM as the unified model provider instead of LangChain"
    )
    LITELLM_ROUTING_STRATEGY: str = Field(
        default="simple-shuffle",
        description="LiteLLM router strategy: simple-shuffle, latency-based, cost-based"
    )
    LITELLM_NUM_RETRIES: int = Field(
        default=3,
        description="Number of retries for LiteLLM requests"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    @field_validator("ALLOWED_ORIGINS")
    @classmethod
    def validate_origins(cls, v: str) -> str:
        """Ensure origins are valid."""
        if not v:
            raise ValueError("ALLOWED_ORIGINS cannot be empty")
        return v

    @property
    def jwks_url(self) -> str:
        """Get LogTo JWKS URL for JWT verification."""
        return f"{self.LOGTO_ENDPOINT.rstrip('/')}/oidc/jwks"

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.ENVIRONMENT.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.ENVIRONMENT.lower() == "development"


# Global settings instance
settings = Settings()
