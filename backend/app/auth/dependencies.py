"""
Authentication dependencies for FastAPI endpoints.

Provides role-based access control:
- require_auth: Requires authenticated user
- require_admin: Requires admin role
"""
import logging
from datetime import datetime
from typing import Dict, Any
from fastapi import HTTPException, status, Depends

from app.auth.jwt_verification import get_current_user
from app.utils.database import get_mongodb
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)


async def require_auth(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
) -> Dict[str, Any]:
    """
    Require authenticated user and fetch from database.

    Args:
        current_user: User info from JWT token
        db: MongoDB database

    Returns:
        User document from database

    Raises:
        HTTPException: If user not found in database
    """
    logto_user_id = current_user.get("logto_user_id")

    # Fetch user from database
    user = await db.users.find_one({"logto_user_id": logto_user_id})

    if not user:
        logger.warning(f"User not found in database: {logto_user_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found. Please complete registration."
        )

    # Update last login
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"last_login": datetime.utcnow()}}
    )

    # Convert ObjectId to string for JSON serialization
    user["_id"] = str(user["_id"])
    user["org_id"] = str(user["org_id"])

    return user


async def require_admin(
    current_user: Dict[str, Any] = Depends(require_auth)
) -> Dict[str, Any]:
    """
    Require admin role.

    Args:
        current_user: Authenticated user from database

    Returns:
        User document

    Raises:
        HTTPException: If user is not an admin
    """
    if current_user.get("role") != "admin":
        logger.warning(f"Non-admin user attempted admin action: {current_user.get('email')}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return current_user
