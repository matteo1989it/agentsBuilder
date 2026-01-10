"""
Configuration for Social Analytics MCP Server.

Environment variables:
- BANG_API_URL: Bang API base URL (default: https://bang.elikona.it/api)
- BANG_API_KEY: Bang API authentication key
- MCP_SERVER_HOST: Host to bind to (default: 0.0.0.0)
- MCP_SERVER_PORT: Port to listen on (default: 8001)
"""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """MCP Server settings."""

    # Bang API
    BANG_API_URL: str = Field(
        default="https://bang.elikona.it/api",
        description="Bang API base URL"
    )
    BANG_API_KEY: str = Field(
        ...,
        description="Bang API authentication key"
    )
    BANG_API_TIMEOUT: int = Field(
        default=30,
        description="Timeout for Bang API requests in seconds"
    )

    # MCP Server
    MCP_SERVER_HOST: str = Field(
        default="0.0.0.0",
        description="Host to bind MCP server to"
    )
    MCP_SERVER_PORT: int = Field(
        default=8001,
        description="Port for MCP server"
    )
    MCP_SERVER_DEBUG: bool = Field(
        default=True,
        description="Enable debug mode"
    )

    # CORS
    ALLOWED_ORIGINS: str = Field(
        default="http://localhost:8000,http://localhost:3000",
        description="CORS allowed origins (comma-separated)"
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "extra": "ignore"
    }

    @property
    def bang_headers(self) -> dict:
        """Get headers for Bang API requests."""
        return {
            "Authorization": f"Bearer {self.BANG_API_KEY}",
            "Content-Type": "application/json"
        }


# Global settings instance
settings = Settings()
