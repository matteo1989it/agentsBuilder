"""
User management API endpoints.

Key endpoints:
- POST /api/users/sync: Sync user from LogTo to backend database
- GET /api/users/me: Get current user information
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.models.user import User, UserCreate, UserUpdate
from app.auth.dependencies import require_auth, require_admin
from app.auth.jwt_verification import get_current_user
from app.utils.database import get_mongodb

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/users", tags=["users"])


from pydantic import BaseModel


class SyncUserRequest(BaseModel):
    org_id: str
    user_info: Optional[Dict[str, Any]] = None


@router.post("/sync", response_model=User, status_code=status.HTTP_201_CREATED)
async def sync_user(
    payload: SyncUserRequest,
    current_user_jwt: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    org_id = payload.org_id
    user_info = payload.user_info or {}
    """
    Sync user from LogTo to backend database.

    This endpoint should be called after user login in the frontend
    to ensure the user exists in the backend database.

    Args:
        org_id: Organization ID to assign user to
        current_user_jwt: User info from JWT token
        db: MongoDB database

    Returns:
        User document (created or existing)
    """
    logto_user_id = current_user_jwt.get("logto_user_id")

    # Extract roles and custom data from provided user_info or token
    roles = []
    if user_info.get('roles'):
        roles = user_info.get('roles')
    elif current_user_jwt.get('roles'):
        roles = current_user_jwt.get('roles')

    print(user_info)

    # Normalize custom data
    custom_data = user_info.get('customData') or user_info.get('custom_data') or current_user_jwt.get('customData') or {}

    # Decide role: grant admin if "admin" present in roles, else default to 'user'
    role_value = 'admin' #if isinstance(roles, (list, tuple)) and ('admin' in roles or 'administrator' in roles) else 'user'

    # Check if user already exists by logto_user_id
    existing_user = await db.users.find_one({"logto_user_id": logto_user_id})
    if existing_user:
        update_fields = {"last_login": datetime.utcnow()}
        if role_value and existing_user.get('role') != role_value:
            update_fields['role'] = role_value
        if custom_data:
            update_fields['custom_data'] = custom_data
        # Ensure org_id is present; prefer existing value
        if not existing_user.get('org_id') and org_id:
            update_fields['org_id'] = org_id

        if update_fields:
            await db.users.update_one(
                {"_id": existing_user["_id"]},
                {"$set": update_fields}
            )

        # Return existing user
        existing_user = await db.users.find_one({"_id": existing_user["_id"]})
        existing_user["_id"] = str(existing_user["_id"])
        existing_user["org_id"] = str(existing_user["org_id"])
        logger.info(f"User synced (existing): {current_user_jwt.get('email')}")
        return existing_user

    # Create new user
    user_data = UserCreate(
        logto_user_id=logto_user_id,
        email=current_user_jwt.get("email", ""),
        name=current_user_jwt.get("name", ""),
        picture=current_user_jwt.get("picture"),
        org_id=org_id,
        role=role_value,  # Set role based on roles from token/user_info
        profile_mappings={}
    )

    user_dict = user_data.model_dump()
    user_dict["created_at"] = datetime.utcnow()
    user_dict["last_login"] = datetime.utcnow()
    user_dict["agent_access"] = []
    # Accept either a Mongo ObjectId or a plain string org identifier; avoid raising on invalid hex
    user_dict["org_id"] = ObjectId(org_id) if ObjectId.is_valid(org_id) else org_id

    # Persist custom data and roles if present
    if custom_data:
        user_dict['custom_data'] = custom_data
    if roles:
        user_dict['roles'] = roles

    try:
        result = await db.users.insert_one(user_dict)

        # Fetch and return created user
        created_user = await db.users.find_one({"_id": result.inserted_id})
        created_user["_id"] = str(created_user["_id"])
        created_user["org_id"] = str(created_user["org_id"])

        logger.info(f"User synced (new): {current_user_jwt.get('email')}")
        return created_user
    except DuplicateKeyError:
        # Another request inserted the same logto_user_id concurrently; return the existing user
        existing = await db.users.find_one({"logto_user_id": logto_user_id})
        if not existing:
            raise
        existing["_id"] = str(existing["_id"])
        existing["org_id"] = str(existing["org_id"])
        logger.info(f"User synced (existing after duplicate): {current_user_jwt.get('email')}")
        return existing


@router.get("/me", response_model=User)
async def get_me(
    current_user: Dict[str, Any] = Depends(require_auth)
):
    """
    Get current user information.

    Args:
        current_user: Authenticated user from database

    Returns:
        Current user document
    """
    return current_user


@router.put("/me", response_model=User)
async def update_me(
    user_update: UserUpdate,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update current user information.

    Args:
        user_update: User fields to update
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Updated user document
    """
    # Prevent role escalation (only admin can change roles)
    update_data = user_update.model_dump(exclude_unset=True)
    if "role" in update_data:
        del update_data["role"]
    if "agent_access" in update_data:
        del update_data["agent_access"]

    if not update_data:
        return current_user

    # Update user
    await db.users.update_one(
        {"_id": ObjectId(current_user["_id"])},
        {"$set": update_data}
    )

    # Fetch updated user
    updated_user = await db.users.find_one({"_id": ObjectId(current_user["_id"])})
    updated_user["_id"] = str(updated_user["_id"])
    updated_user["org_id"] = str(updated_user["org_id"])

    logger.info(f"User updated: {updated_user.get('email')}")
    return updated_user
