"""
User data models.

Schema based on CLAUDE.md specification:
- logto_user_id: From LogTo authentication
- org_id: Organization membership
- role: "admin" | "user"
- agent_access: List of accessible agent IDs
- profile_mappings: Social media profile mappings
"""
from datetime import datetime
from typing import Optional, Dict, List
from pydantic import BaseModel, Field, EmailStr
from bson import ObjectId


class PyObjectId(ObjectId):
    """Custom ObjectId type for Pydantic."""

    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v, _info=None):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, _core_schema, handler):
        return {"type": "string"}

class AuthenticatedUser(BaseModel):
    """Docstring per AuthenticatedUser"""
    _id: str
    org_id: str


class UserBase(BaseModel):
    """Base user model with common fields."""
    email: EmailStr
    name: str = Field(..., min_length=1, max_length=255)
    picture: Optional[str] = None
    role: str = Field(default="user", pattern="^(admin|user)$")


class UserCreate(UserBase):
    """Model for creating a new user."""
    logto_user_id: str = Field(..., description="LogTo user ID from JWT")
    org_id: str = Field(..., description="Organization ID")
    profile_mappings: Optional[Dict[str, str]] = Field(
        default_factory=dict,
        description="Social profile mappings (e.g., instagram_profile_id)"
    )


class UserUpdate(BaseModel):
    """Model for updating a user."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    picture: Optional[str] = None
    role: Optional[str] = Field(None, pattern="^(admin|user)$")
    agent_access: Optional[List[str]] = Field(None, description="List of agent IDs")
    profile_mappings: Optional[Dict[str, str]] = None


class User(UserBase):
    """User model for API responses."""
    id: str = Field(alias="_id")
    logto_user_id: str
    org_id: str
    agent_access: List[str] = Field(default_factory=list)
    profile_mappings: Dict[str, str] = Field(default_factory=dict)
    created_at: datetime
    last_login: Optional[datetime] = None

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "_id": "507f1f77bcf86cd799439011",
                "logto_user_id": "logto_abc123",
                "email": "user@example.com",
                "name": "John Doe",
                "picture": "https://example.com/avatar.jpg",
                "org_id": "507f1f77bcf86cd799439012",
                "role": "user",
                "agent_access": ["507f1f77bcf86cd799439013"],
                "profile_mappings": {
                    "instagram_profile_id": "instagram_123",
                    "facebook_page_id": "fb_456"
                },
                "created_at": "2025-01-09T00:00:00Z",
                "last_login": "2025-01-10T12:00:00Z"
            }
        }
    }


class UserInDB(User):
    """User model as stored in database (includes internal fields)."""
    pass
