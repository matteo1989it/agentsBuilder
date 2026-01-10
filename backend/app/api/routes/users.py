"""
User management API endpoints.

Key endpoints:
- POST /api/users/sync: Sync user from LogTo to backend database
- GET /api/users/me: Get current user information
"""
import logging
from datetime import datetime
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.models.user import User, UserCreate, UserUpdate
from app.auth.dependencies import require_auth, require_admin
from app.auth.jwt_verification import get_current_user
from app.utils.database import get_mongodb

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/users", tags=["users"])


@router.post("/sync", response_model=User, status_code=status.HTTP_201_CREATED)
async def sync_user(
    org_id: str,
    current_user_jwt: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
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

    # Check if user already exists
    existing_user = await db.users.find_one({"logto_user_id": logto_user_id})

    if existing_user:
        # Update last login
        await db.users.update_one(
            {"_id": existing_user["_id"]},
            {"$set": {"last_login": datetime.utcnow()}}
        )

        # Return existing user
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
        role="user",  # Default role
        profile_mappings={}
    )

    user_dict = user_data.model_dump()
    user_dict["created_at"] = datetime.utcnow()
    user_dict["last_login"] = datetime.utcnow()
    user_dict["agent_access"] = []
    user_dict["org_id"] = ObjectId(org_id)

    result = await db.users.insert_one(user_dict)

    # Fetch and return created user
    created_user = await db.users.find_one({"_id": result.inserted_id})
    created_user["_id"] = str(created_user["_id"])
    created_user["org_id"] = str(created_user["org_id"])

    logger.info(f"User synced (new): {current_user_jwt.get('email')}")
    return created_user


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
