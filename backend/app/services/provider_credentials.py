"""
Provider credentials service.

Loads organization/workspace level AI provider credentials and merges
workspace overrides on top of organization defaults.
"""
from __future__ import annotations

from typing import Dict, Any, Optional
from datetime import datetime
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings as app_settings


def _env_defaults() -> Dict[str, Any]:
    return {
        "openai": {
            "api_key": app_settings.OPENAI_API_KEY if hasattr(app_settings, "OPENAI_API_KEY") else None,
            "enabled": bool(getattr(app_settings, "OPENAI_API_KEY", None)),
            "from_env": True,
        },
        "anthropic": {
            "api_key": app_settings.ANTHROPIC_API_KEY if hasattr(app_settings, "ANTHROPIC_API_KEY") else None,
            "enabled": bool(getattr(app_settings, "ANTHROPIC_API_KEY", None)),
            "from_env": True,
        },
        "ollama": {
            "base_url": app_settings.OLLAMA_BASE_URL if hasattr(app_settings, "OLLAMA_BASE_URL") else "http://localhost:11434",
            "enabled": True,
            "from_env": True,
        },
    }


def _merge_credentials(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged = {**base}
    for provider, config in override.items():
        if provider not in merged:
            merged[provider] = config
            continue
        merged[provider] = {**merged[provider], **config}
    return merged


async def get_provider_credentials(
    db: AsyncIOMotorDatabase,
    org_id: str,
    workspace_id: Optional[str] = None
) -> Dict[str, Any]:
    """Fetch provider credentials for org and optional workspace."""
    defaults = _env_defaults()

    org_doc = await db.provider_credentials.find_one({
        "org_id": ObjectId(org_id),
        "workspace_id": {"$exists": False}
    })

    org_creds = org_doc or {}
    org_config = {
        "openai": org_creds.get("openai", defaults["openai"]),
        "anthropic": org_creds.get("anthropic", defaults["anthropic"]),
        "ollama": org_creds.get("ollama", defaults["ollama"]),
    }

    if not workspace_id:
        return _merge_credentials(defaults, org_config)

    workspace_doc = await db.provider_credentials.find_one({
        "org_id": ObjectId(org_id),
        "workspace_id": ObjectId(workspace_id),
    })

    if not workspace_doc:
        return _merge_credentials(defaults, org_config)

    workspace_config = {
        "openai": workspace_doc.get("openai", {}),
        "anthropic": workspace_doc.get("anthropic", {}),
        "ollama": workspace_doc.get("ollama", {}),
    }

    return _merge_credentials(_merge_credentials(defaults, org_config), workspace_config)


async def upsert_provider_credentials(
    db: AsyncIOMotorDatabase,
    org_id: str,
    update_doc: Dict[str, Any],
    workspace_id: Optional[str] = None
) -> None:
    """Upsert provider credentials for org/workspace."""
    query = {"org_id": ObjectId(org_id)}
    if workspace_id:
        query["workspace_id"] = ObjectId(workspace_id)

    update_doc["org_id"] = ObjectId(org_id)
    if workspace_id:
        update_doc["workspace_id"] = ObjectId(workspace_id)

    await db.provider_credentials.update_one(
        query,
        {"$set": update_doc, "$setOnInsert": {"created_at": datetime.utcnow()}},
        upsert=True,
    )
