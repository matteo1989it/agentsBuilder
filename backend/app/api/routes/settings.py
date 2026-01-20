"""
Settings API endpoints.

Endpoints for managing platform settings:
- GET/PUT /api/settings/providers - Manage AI provider credentials (admin only)
- GET /api/settings/providers/available - List providers with configured credentials
- GET /api/providers/{provider}/models - Fetch available models from provider
"""
import logging
import httpx
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field
from bson import ObjectId
from datetime import datetime

from app.auth.dependencies import require_admin, require_auth
from app.utils.database import get_mongodb
from app.config import settings as app_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/settings", tags=["settings"])


# Pydantic models
class ProviderCredential(BaseModel):
    """Credential for a single provider."""
    api_key: Optional[str] = Field(default=None, description="API key (masked in responses)")
    base_url: Optional[str] = Field(default=None, description="Base URL for self-hosted providers")
    enabled: bool = Field(default=True, description="Whether this provider is enabled")


class ProviderCredentialsUpdate(BaseModel):
    """Request model for updating provider credentials."""
    openai: Optional[ProviderCredential] = None
    anthropic: Optional[ProviderCredential] = None
    ollama: Optional[ProviderCredential] = None


class ProviderCredentialsResponse(BaseModel):
    """Response model for provider credentials (keys masked)."""
    openai: Dict[str, Any]
    anthropic: Dict[str, Any]
    ollama: Dict[str, Any]


class AvailableProvider(BaseModel):
    """Response model for an available provider."""
    id: str
    name: str
    enabled: bool
    configured: bool


class ModelInfo(BaseModel):
    """Response model for a model."""
    id: str
    name: str
    provider: str
    context_length: Optional[int] = None
    description: Optional[str] = None


def mask_api_key(key: Optional[str]) -> Optional[str]:
    """Mask API key for safe display."""
    if not key:
        return None
    if len(key) <= 8:
        return "****"
    return f"{key[:4]}...{key[-4:]}"


async def get_provider_credentials(db: AsyncIOMotorDatabase, org_id: str) -> Dict[str, Any]:
    """Get provider credentials for an organization."""
    doc = await db.provider_credentials.find_one({"org_id": ObjectId(org_id)})

    if not doc:
        # Return defaults from environment variables
        return {
            "openai": {
                "api_key": app_settings.OPENAI_API_KEY if hasattr(app_settings, 'OPENAI_API_KEY') else None,
                "enabled": bool(getattr(app_settings, 'OPENAI_API_KEY', None)),
                "from_env": True
            },
            "anthropic": {
                "api_key": app_settings.ANTHROPIC_API_KEY if hasattr(app_settings, 'ANTHROPIC_API_KEY') else None,
                "enabled": bool(getattr(app_settings, 'ANTHROPIC_API_KEY', None)),
                "from_env": True
            },
            "ollama": {
                "base_url": app_settings.OLLAMA_BASE_URL if hasattr(app_settings, 'OLLAMA_BASE_URL') else "http://localhost:11434",
                "enabled": True,
                "from_env": True
            }
        }

    return {
        "openai": doc.get("openai", {"enabled": False}),
        "anthropic": doc.get("anthropic", {"enabled": False}),
        "ollama": doc.get("ollama", {"base_url": "http://localhost:11434", "enabled": True})
    }


@router.get("/providers")
async def get_providers_settings(
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get AI provider credentials settings (admin only).
    API keys are masked in the response.
    """
    org_id = current_user.get("org_id")
    credentials = await get_provider_credentials(db, org_id)

    # Mask API keys in response
    return {
        "openai": {
            "api_key": mask_api_key(credentials["openai"].get("api_key")),
            "enabled": credentials["openai"].get("enabled", False),
            "configured": bool(credentials["openai"].get("api_key")),
            "from_env": credentials["openai"].get("from_env", False)
        },
        "anthropic": {
            "api_key": mask_api_key(credentials["anthropic"].get("api_key")),
            "enabled": credentials["anthropic"].get("enabled", False),
            "configured": bool(credentials["anthropic"].get("api_key")),
            "from_env": credentials["anthropic"].get("from_env", False)
        },
        "ollama": {
            "base_url": credentials["ollama"].get("base_url", "http://localhost:11434"),
            "enabled": credentials["ollama"].get("enabled", True),
            "configured": True,  # Ollama doesn't need API key
            "from_env": credentials["ollama"].get("from_env", False)
        }
    }


@router.put("/providers")
async def update_providers_settings(
    update: ProviderCredentialsUpdate,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update AI provider credentials settings (admin only).
    """
    org_id = current_user.get("org_id")

    # Get existing credentials
    existing = await db.provider_credentials.find_one({"org_id": ObjectId(org_id)})

    update_doc = {
        "org_id": ObjectId(org_id),
        "updated_at": datetime.utcnow(),
        "updated_by": ObjectId(current_user["_id"])
    }

    if existing:
        # Preserve existing values, only update provided fields
        if update.openai:
            update_doc["openai"] = {
                "api_key": update.openai.api_key if update.openai.api_key else existing.get("openai", {}).get("api_key"),
                "enabled": update.openai.enabled
            }
        else:
            update_doc["openai"] = existing.get("openai", {})

        if update.anthropic:
            update_doc["anthropic"] = {
                "api_key": update.anthropic.api_key if update.anthropic.api_key else existing.get("anthropic", {}).get("api_key"),
                "enabled": update.anthropic.enabled
            }
        else:
            update_doc["anthropic"] = existing.get("anthropic", {})

        if update.ollama:
            update_doc["ollama"] = {
                "base_url": update.ollama.base_url or existing.get("ollama", {}).get("base_url", "http://localhost:11434"),
                "enabled": update.ollama.enabled
            }
        else:
            update_doc["ollama"] = existing.get("ollama", {})
    else:
        # Create new document
        update_doc["created_at"] = datetime.utcnow()
        if update.openai:
            update_doc["openai"] = {
                "api_key": update.openai.api_key,
                "enabled": update.openai.enabled
            }
        if update.anthropic:
            update_doc["anthropic"] = {
                "api_key": update.anthropic.api_key,
                "enabled": update.anthropic.enabled
            }
        if update.ollama:
            update_doc["ollama"] = {
                "base_url": update.ollama.base_url or "http://localhost:11434",
                "enabled": update.ollama.enabled
            }

    # Upsert the document
    await db.provider_credentials.update_one(
        {"org_id": ObjectId(org_id)},
        {"$set": update_doc},
        upsert=True
    )

    # Return masked response
    return await get_providers_settings(current_user, db)


@router.get("/providers/available", response_model=List[AvailableProvider])
async def get_available_providers(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get list of providers that have been configured and enabled.
    This is used to populate the provider dropdown in agent forms.
    """
    org_id = current_user.get("org_id")
    credentials = await get_provider_credentials(db, org_id)

    providers = []

    # OpenAI
    openai_configured = bool(credentials["openai"].get("api_key"))
    openai_enabled = credentials["openai"].get("enabled", False)
    if openai_configured and openai_enabled:
        providers.append(AvailableProvider(
            id="openai",
            name="OpenAI",
            enabled=True,
            configured=True
        ))

    # Anthropic
    anthropic_configured = bool(credentials["anthropic"].get("api_key"))
    anthropic_enabled = credentials["anthropic"].get("enabled", False)
    if anthropic_configured and anthropic_enabled:
        providers.append(AvailableProvider(
            id="anthropic",
            name="Anthropic",
            enabled=True,
            configured=True
        ))

    # Ollama (always available if enabled, no API key needed)
    ollama_enabled = credentials["ollama"].get("enabled", True)
    if ollama_enabled:
        providers.append(AvailableProvider(
            id="ollama",
            name="Ollama (Local)",
            enabled=True,
            configured=True
        ))

    return providers


# Provider-specific model fetching endpoints
providers_router = APIRouter(prefix="/api/providers", tags=["providers"])


@providers_router.get("/{provider}/models", response_model=List[ModelInfo])
async def get_provider_models(
    provider: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Fetch available models from a provider's API.
    """
    org_id = current_user.get("org_id")
    credentials = await get_provider_credentials(db, org_id)

    if provider == "openai":
        return await _fetch_openai_models(credentials["openai"])
    elif provider == "anthropic":
        return await _fetch_anthropic_models(credentials["anthropic"])
    elif provider == "ollama":
        return await _fetch_ollama_models(credentials["ollama"])
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown provider: {provider}"
        )


async def _fetch_openai_models(credentials: Dict[str, Any]) -> List[ModelInfo]:
    """Fetch models from OpenAI API."""
    api_key = credentials.get("api_key")
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OpenAI API key not configured"
        )

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.openai.com/v1/models",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=30.0
            )
            response.raise_for_status()
            data = response.json()

            # Filter for chat models
            chat_models = []
            for model in data.get("data", []):
                model_id = model.get("id", "")
                # Filter for GPT models that support chat
                if any(prefix in model_id for prefix in ["gpt-4", "gpt-3.5", "o1", "o3"]):
                    # Skip fine-tuned models and older versions
                    if "ft:" not in model_id and "instruct" not in model_id:
                        chat_models.append(ModelInfo(
                            id=model_id,
                            name=model_id,
                            provider="openai",
                            description=f"OpenAI {model_id}"
                        ))

            # Sort by model name (GPT-4 first, then GPT-3.5)
            chat_models.sort(key=lambda m: (
                0 if "gpt-4" in m.id else (1 if "gpt-3.5" in m.id else 2),
                m.id
            ))

            return chat_models

    except httpx.HTTPStatusError as e:
        logger.error(f"OpenAI API error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch OpenAI models: {e.response.text}"
        )
    except Exception as e:
        logger.error(f"Error fetching OpenAI models: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch OpenAI models: {str(e)}"
        )


async def _fetch_anthropic_models(credentials: Dict[str, Any]) -> List[ModelInfo]:
    """
    Return available Anthropic models.
    Anthropic doesn't have a public models API, so we return a curated list.
    """
    api_key = credentials.get("api_key")
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Anthropic API key not configured"
        )

    # Anthropic doesn't have a models list API, return known models
    return [
        ModelInfo(
            id="claude-sonnet-4-20250514",
            name="Claude Sonnet 4",
            provider="anthropic",
            context_length=200000,
            description="Most intelligent model, best for complex tasks"
        ),
        ModelInfo(
            id="claude-opus-4-20250514",
            name="Claude Opus 4",
            provider="anthropic",
            context_length=200000,
            description="Highest capability model for complex reasoning"
        ),
        ModelInfo(
            id="claude-3-5-sonnet-20241022",
            name="Claude 3.5 Sonnet",
            provider="anthropic",
            context_length=200000,
            description="Best balance of intelligence and speed"
        ),
        ModelInfo(
            id="claude-3-5-haiku-20241022",
            name="Claude 3.5 Haiku",
            provider="anthropic",
            context_length=200000,
            description="Fastest and most affordable"
        ),
        ModelInfo(
            id="claude-3-opus-20240229",
            name="Claude 3 Opus",
            provider="anthropic",
            context_length=200000,
            description="Most capable Claude 3 model"
        ),
        ModelInfo(
            id="claude-3-sonnet-20240229",
            name="Claude 3 Sonnet",
            provider="anthropic",
            context_length=200000,
            description="Balance of intelligence and speed"
        ),
        ModelInfo(
            id="claude-3-haiku-20240307",
            name="Claude 3 Haiku",
            provider="anthropic",
            context_length=200000,
            description="Fastest Claude 3 model"
        ),
    ]


async def _fetch_ollama_models(credentials: Dict[str, Any]) -> List[ModelInfo]:
    """Fetch models from local Ollama server."""
    base_url = credentials.get("base_url", "http://localhost:11434")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{base_url}/api/tags",
                timeout=10.0
            )
            response.raise_for_status()
            data = response.json()

            models = []
            for model in data.get("models", []):
                model_name = model.get("name", "")
                models.append(ModelInfo(
                    id=model_name,
                    name=model_name,
                    provider="ollama",
                    description=f"Local Ollama model: {model_name}"
                ))

            # Sort alphabetically
            models.sort(key=lambda m: m.name)

            return models

    except httpx.ConnectError:
        logger.warning(f"Could not connect to Ollama at {base_url}")
        # Return empty list if Ollama is not running
        return []
    except Exception as e:
        logger.error(f"Error fetching Ollama models: {e}")
        return []
