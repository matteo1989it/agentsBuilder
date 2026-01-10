"""
Conversation data models.

Schema based on CLAUDE.md specification:
- user_id: Owner of the conversation
- agent_id: Agent being conversed with
- messages: Array of messages with role and content
- status: "active" | "archived"
"""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from bson import ObjectId


class Message(BaseModel):
    """Individual message in a conversation."""
    role: str = Field(..., pattern="^(user|assistant|system)$", description="Message role")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    model_config = {
        "json_schema_extra": {
            "example": {
                "role": "user",
                "content": "What's my Instagram engagement rate?",
                "timestamp": "2025-01-10T12:00:00Z"
            }
        }
    }


class ConversationBase(BaseModel):
    """Base conversation model."""
    status: str = Field(default="active", pattern="^(active|archived)$")


class ConversationCreate(ConversationBase):
    """Model for creating a new conversation."""
    user_id: str = Field(..., description="User ID")
    agent_id: str = Field(..., description="Agent ID")
    messages: List[Message] = Field(default_factory=list)


class ConversationUpdate(BaseModel):
    """Model for updating a conversation."""
    status: Optional[str] = Field(None, pattern="^(active|archived)$")
    messages: Optional[List[Message]] = None


class Conversation(ConversationBase):
    """Conversation model for API responses."""
    id: str = Field(alias="_id")
    user_id: str
    agent_id: str
    messages: List[Message] = Field(default_factory=list)
    created_at: datetime
    last_message_at: Optional[datetime] = None

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "_id": "507f1f77bcf86cd799439011",
                "user_id": "507f1f77bcf86cd799439012",
                "agent_id": "507f1f77bcf86cd799439013",
                "messages": [
                    {
                        "role": "user",
                        "content": "What's my engagement rate?",
                        "timestamp": "2025-01-10T12:00:00Z"
                    },
                    {
                        "role": "assistant",
                        "content": "Your engagement rate is 4.2%",
                        "timestamp": "2025-01-10T12:00:05Z"
                    }
                ],
                "status": "active",
                "created_at": "2025-01-10T12:00:00Z",
                "last_message_at": "2025-01-10T12:00:05Z"
            }
        }
    }


class ConversationInDB(Conversation):
    """Conversation model as stored in database."""
    pass
