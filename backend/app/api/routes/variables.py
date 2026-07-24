"""
Variable management API endpoints.

Endpoints for managing variables across different scopes:
- GET/PUT /api/variables/organization - Organization variables (admin only)
- GET/PUT /api/variables/agent/{id} - Agent variables (admin only)
- GET/PUT /api/variables/user/me - User variables
- GET/PUT/DELETE /api/variables/session/{conversation_id} - Session variables
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Body
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel

from app.variables.service import VariableService
from app.variables.types import VariableScope, VariableSchema
from app.variables.interpolation import VariableInterpolator
from app.auth.dependencies import require_auth, require_admin
from app.utils.database import get_mongodb

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/variables", tags=["variables"])


class VariablesUpdate(BaseModel):
    """Model for updating variables."""
    variables: Dict[str, Any]
    merge: bool = True  # If True, merge with existing; if False, replace


class PreviewRequest(BaseModel):
    """Model for template preview request."""
    template: str
    agent_id: str
    user_id: str | None = None
    runtime_context: Dict[str, Any] | None = None


class VariableSchemaUpdate(BaseModel):
    """Model for variable schema updates."""
    schemas: List[VariableSchema]


# Organization Variables

@router.get("/organization")
async def get_organization_variables(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get organization variables.

    Args:
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Organization variables
    """
    service = VariableService(db)
    variables = await service.get_variables(
        VariableScope.ORGANIZATION,
        current_user["org_id"]
    )
    return {"variables": variables}


@router.put("/organization")
async def update_organization_variables(
    update: VariablesUpdate,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update organization variables (admin only).

    Args:
        update: Variables update data
        current_user: Authenticated admin user
        db: MongoDB database

    Returns:
        Updated variables
    """
    service = VariableService(db)
    variables = await service.update_variables(
        VariableScope.ORGANIZATION,
        current_user["org_id"],
        update.variables,
        merge=update.merge,
        updated_by=str(current_user.get("_id"))
    )
    return {"variables": variables}


# Agent Variables

@router.get("/agent/{agent_id}")
async def get_agent_variables(
    agent_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get agent variables.

    Args:
        agent_id: Agent ID
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Agent variables
    """
    # Check access to agent
    if current_user["role"] != "admin":
        if agent_id not in current_user.get("agent_access", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this agent"
            )

    service = VariableService(db)
    variables = await service.get_variables(
        VariableScope.AGENT,
        agent_id
    )
    return {"variables": variables}


@router.put("/agent/{agent_id}")
async def update_agent_variables(
    agent_id: str,
    update: VariablesUpdate,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update agent variables (admin only).

    Args:
        agent_id: Agent ID
        update: Variables update data
        current_user: Authenticated admin user
        db: MongoDB database

    Returns:
        Updated variables
    """
    # Verify agent belongs to user's org
    from bson import ObjectId
    agent = await db.agents.find_one({"_id": ObjectId(agent_id)})
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )
    if str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot update agent from different organization"
        )

    service = VariableService(db)
    variables = await service.update_variables(
        VariableScope.AGENT,
        agent_id,
        update.variables,
        merge=update.merge,
        updated_by=str(current_user.get("_id"))
    )
    return {"variables": variables}


# User Variables

@router.get("/user/me")
async def get_my_variables(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get current user's variables.

    Args:
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        User variables
    """
    service = VariableService(db)
    variables = await service.get_variables(
        VariableScope.USER,
        current_user["_id"]
    )
    return {"variables": variables}


@router.put("/user/me")
async def update_my_variables(
    update: VariablesUpdate,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update current user's variables.

    Args:
        update: Variables update data
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Updated variables
    """
    service = VariableService(db)
    variables = await service.update_variables(
        VariableScope.USER,
        current_user["_id"],
        update.variables,
        merge=update.merge,
        updated_by=str(current_user.get("_id"))
    )
    return {"variables": variables}



# Session Variables

@router.get("/session/{conversation_id}")
async def get_session_variables(
    conversation_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get session variables for a conversation.

    Session variables are temporary and expire after 24 hours (configurable).

    Args:
        conversation_id: Conversation ID
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Session variables

    Raises:
        HTTPException: If conversation not found or access denied
    """
    from bson import ObjectId

    # Verify conversation exists and belongs to user
    conversation = await db.conversations.find_one({"_id": ObjectId(conversation_id)})
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    if str(conversation["user_id"]) != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this conversation"
        )

    service = VariableService(db)
    variables = await service.get_variables(
        VariableScope.SESSION,
        conversation_id
    )
    return {"variables": variables}


@router.put("/session/{conversation_id}")
async def update_session_variables(
    conversation_id: str,
    update: VariablesUpdate,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update session variables for a conversation.

    Session variables are temporary and expire after 24 hours.
    Each update refreshes the expiration time.

    Args:
        conversation_id: Conversation ID
        update: Variables update data
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Updated session variables

    Raises:
        HTTPException: If conversation not found or access denied
    """
    from bson import ObjectId

    # Verify conversation exists and belongs to user
    conversation = await db.conversations.find_one({"_id": ObjectId(conversation_id)})
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    if str(conversation["user_id"]) != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this conversation"
        )

    service = VariableService(db)
    variables = await service.update_variables(
        VariableScope.SESSION,
        conversation_id,
        update.variables,
        merge=update.merge,
        updated_by=str(current_user.get("_id"))
    )
    return {"variables": variables}


@router.delete("/session/{conversation_id}")
async def delete_session_variables(
    conversation_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Delete session variables for a conversation.

    Note: Session variables automatically expire after 24 hours via MongoDB TTL.
    This endpoint allows manual deletion before expiration.

    Args:
        conversation_id: Conversation ID
        current_user: Authenticated user
        db: MongoDB database

    Raises:
        HTTPException: If conversation not found or access denied
    """
    from bson import ObjectId

    # Verify conversation exists and belongs to user
    conversation = await db.conversations.find_one({"_id": ObjectId(conversation_id)})
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    if str(conversation["user_id"]) != current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this conversation"
        )

    service = VariableService(db)
    await service.delete_session_variables(conversation_id)
    return {"message": "Session variables deleted successfully"}


# Variable schema definitions

@router.get("/definitions/{scope}/{scope_id}")
async def get_variable_definitions(
    scope: VariableScope,
    scope_id: str,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """Get variable schema definitions for a scope."""
    doc = await db.variable_definitions.find_one({
        "scope": scope.value,
        "scope_id": scope_id
    })
    return {"schemas": (doc or {}).get("schemas", [])}


@router.put("/definitions/{scope}/{scope_id}")
async def update_variable_definitions(
    scope: VariableScope,
    scope_id: str,
    update: VariableSchemaUpdate,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """Update variable schema definitions for a scope."""
    await db.variable_definitions.update_one(
        {"scope": scope.value, "scope_id": scope_id},
        {"$set": {"schemas": [schema.dict() for schema in update.schemas], "updated_at": datetime.utcnow()}},
        upsert=True
    )
    return {"schemas": [schema.dict() for schema in update.schemas]}


# Variable history

@router.get("/history")
async def get_variable_history(
    scope: VariableScope,
    scope_id: str,
    limit: int = 100,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """Get variable change history for a scope."""
    cursor = db.variable_history.find({
        "scope": scope.value,
        "scope_id": scope_id
    }).sort("updated_at", -1).limit(limit)

    history = []
    async for entry in cursor:
        entry["_id"] = str(entry["_id"])
        history.append(entry)

    return {"history": history}

# Template Preview

@router.post("/preview")
async def preview_template(
    request: PreviewRequest,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Preview template interpolation with current variables.

    Useful for testing prompts before saving agents.

    Args:
        request: Preview request with template and context
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Preview with rendered template and debugging info
    """
    from bson import ObjectId

    # Use current user if user_id not specified
    user_id = request.user_id if request.user_id else current_user["_id"]

    # Verify agent access
    agent = await db.agents.find_one({"_id": ObjectId(request.agent_id)})
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )

    if current_user["role"] != "admin":
        if request.agent_id not in current_user.get("agent_access", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this agent"
            )

    # Build variable context
    service = VariableService(db)
    context = await service.build_context(
        org_id=current_user["org_id"],
        agent_id=request.agent_id,
        user_id=user_id,
        conversation_id=None,
        runtime_context=request.runtime_context
    )

    # Preview template
    interpolator = VariableInterpolator()
    preview = interpolator.preview(request.template, context)

    return preview
class VariableSchemaUpdate(BaseModel):
    schemas: List[VariableSchema]
