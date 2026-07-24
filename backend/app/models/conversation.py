"""
Conversation data models.

Schema based on CLAUDE.md specification:
- user_id: Owner of the conversation
- agent_id: Agent being conversed with
- messages: Array of messages with role and content
- status: "active" | "archived"
- title: Optional conversation title (auto-generated or user-set)
- feedback: Message-level feedback (thumbs up/down)
"""
from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from bson import ObjectId
from enum import Enum


class FeedbackType(str, Enum):
    """Feedback type for messages."""
    POSITIVE = "positive"
    NEGATIVE = "negative"


class MessageFeedback(BaseModel):
    """Feedback on a specific message."""
    type: FeedbackType = Field(..., description="Feedback type")
    comment: Optional[str] = Field(None, max_length=500, description="Optional feedback comment")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Message(BaseModel):
    """Individual message in a conversation."""
    id: Optional[str] = Field(None, description="Message ID for referencing")
    role: str = Field(..., pattern="^(user|assistant|system)$", description="Message role")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    feedback: Optional[MessageFeedback] = Field(None, description="User feedback on this message")
    regenerated: bool = Field(default=False, description="Whether this message was regenerated")

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "msg_123",
                "role": "user",
                "content": "What's my Instagram engagement rate?",
                "timestamp": "2025-01-10T12:00:00Z",
                "feedback": None,
                "regenerated": False
            }
        }
    }


class ConversationBase(BaseModel):
    """Base conversation model."""
    status: str = Field(default="active", pattern="^(active|archived)$")
    title: Optional[str] = Field(None, max_length=200, description="Conversation title")


class ConversationCreate(ConversationBase):
    """Model for creating a new conversation."""
    user_id: str = Field(..., description="User ID")
    agent_id: str = Field(..., description="Agent ID")
    messages: List[Message] = Field(default_factory=list)


class ConversationUpdate(BaseModel):
    """Model for updating a conversation."""
    status: Optional[str] = Field(None, pattern="^(active|archived)$")
    title: Optional[str] = Field(None, max_length=200)


class MessageFeedbackRequest(BaseModel):
    """Request model for adding feedback to a message."""
    message_id: str = Field(..., description="ID of the message to add feedback to")
    feedback_type: FeedbackType = Field(..., description="Type of feedback")
    comment: Optional[str] = Field(None, max_length=500, description="Optional comment")


class Conversation(ConversationBase):
    """Conversation model for API responses."""
    id: str = Field(alias="_id")
    user_id: str
    agent_id: str
    agent_name: Optional[str] = Field(None, description="Agent name for display")
    messages: List[Message] = Field(default_factory=list)
    created_at: datetime
    last_message_at: Optional[datetime] = None
    message_count: Optional[int] = Field(None, description="Total message count")

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "example": {
                "_id": "507f1f77bcf86cd799439011",
                "user_id": "507f1f77bcf86cd799439012",
                "agent_id": "507f1f77bcf86cd799439013",
                "agent_name": "Social Analytics Expert",
                "title": "Instagram engagement analysis",
                "messages": [
                    {
                        "id": "msg_001",
                        "role": "user",
                        "content": "What's my engagement rate?",
                        "timestamp": "2025-01-10T12:00:00Z"
                    },
                    {
                        "id": "msg_002",
                        "role": "assistant",
                        "content": "Your engagement rate is 4.2%",
                        "timestamp": "2025-01-10T12:00:05Z"
                    }
                ],
                "status": "active",
                "created_at": "2025-01-10T12:00:00Z",
                "last_message_at": "2025-01-10T12:00:05Z",
                "message_count": 2
            }
        }
    }


class ConversationSummary(BaseModel):
    """Lightweight conversation summary for listing."""
    id: str = Field(alias="_id")
    user_id: str
    agent_id: str
    agent_name: Optional[str] = None
    title: Optional[str] = None
    status: str
    created_at: datetime
    last_message_at: Optional[datetime] = None
    message_count: int = 0
    last_message_preview: Optional[str] = Field(None, max_length=100, description="Preview of last message")

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }


class ConversationInDB(Conversation):
    """Conversation model as stored in database."""
    pass
