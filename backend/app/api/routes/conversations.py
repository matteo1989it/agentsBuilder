"""
Conversation management API routes.

Provides REST endpoints for:
- Listing conversations
- Getting conversation details with messages
- Updating conversation (rename, archive)
- Deleting conversations
- Adding feedback to messages
"""
import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.utils.database import get_mongodb
from app.auth.dependencies import require_auth
from app.models.conversation import (
    Conversation,
    ConversationSummary,
    ConversationUpdate,
    MessageFeedbackRequest,
    FeedbackType,
    MessageFeedback,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def generate_title_from_message(message: str) -> str:
    """Generate a conversation title from the first message."""
    # Take first 50 chars or first sentence
    message = message.strip()
    if len(message) <= 50:
        return message

    # Try to find first sentence
    for end in ['. ', '? ', '! ', '\n']:
        pos = message.find(end)
        if 0 < pos < 80:
            return message[:pos + 1]

    # Just truncate
    return message[:50] + "..."


@router.get("", response_model=List[ConversationSummary])
async def list_conversations(
    agent_id: Optional[str] = Query(None, description="Filter by agent ID"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status (active/archived)"),
    search: Optional[str] = Query(None, description="Search in title or messages"),
    limit: int = Query(50, ge=1, le=100, description="Max results"),
    skip: int = Query(0, ge=0, description="Results to skip"),
    current_user: dict = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
):
    """
    List conversations for the current user.

    Returns lightweight summaries without full message content.
    """
    user_id = current_user["_id"]

    # Build query
    query = {"user_id": user_id}

    if agent_id:
        query["agent_id"] = agent_id

    if status_filter:
        query["status"] = status_filter

    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"messages.content": {"$regex": search, "$options": "i"}},
        ]

    # Fetch conversations
    cursor = db.conversations.find(query).sort("last_message_at", -1).skip(skip).limit(limit)
    conversations = await cursor.to_list(length=limit)

    # Get agent names
    agent_ids = list(set(c.get("agent_id") for c in conversations if c.get("agent_id")))
    agents_map = {}
    if agent_ids:
        agents = await db.agents.find(
            {"_id": {"$in": [ObjectId(aid) for aid in agent_ids]}},
            {"name": 1}
        ).to_list(length=100)
        agents_map = {str(a["_id"]): a["name"] for a in agents}

    # Build summaries
    summaries = []
    for conv in conversations:
        messages = conv.get("messages", [])
        last_message = messages[-1] if messages else None

        summaries.append(ConversationSummary(
            _id=str(conv["_id"]),
            user_id=conv["user_id"],
            agent_id=conv["agent_id"],
            agent_name=agents_map.get(conv["agent_id"]),
            title=conv.get("title"),
            status=conv.get("status", "active"),
            created_at=conv.get("created_at", datetime.utcnow()),
            last_message_at=conv.get("last_message_at"),
            message_count=len(messages),
            last_message_preview=last_message["content"][:100] if last_message else None,
        ))

    return summaries


@router.get("/{conversation_id}", response_model=Conversation)
async def get_conversation(
    conversation_id: str,
    current_user: dict = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
):
    """
    Get a conversation with all messages.
    """
    user_id = current_user["_id"]

    try:
        conv = await db.conversations.find_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id,
        })
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid conversation ID")

    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    # Get agent name
    agent_name = None
    if conv.get("agent_id"):
        try:
            agent = await db.agents.find_one({"_id": ObjectId(conv["agent_id"])}, {"name": 1})
            if agent:
                agent_name = agent["name"]
        except Exception:
            pass

    messages = conv.get("messages", [])

    return Conversation(
        _id=str(conv["_id"]),
        user_id=conv["user_id"],
        agent_id=conv["agent_id"],
        agent_name=agent_name,
        title=conv.get("title"),
        status=conv.get("status", "active"),
        messages=messages,
        created_at=conv.get("created_at", datetime.utcnow()),
        last_message_at=conv.get("last_message_at"),
        message_count=len(messages),
    )


@router.patch("/{conversation_id}", response_model=Conversation)
async def update_conversation(
    conversation_id: str,
    update: ConversationUpdate,
    current_user: dict = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
):
    """
    Update a conversation (rename, archive/unarchive).
    """
    user_id = current_user["_id"]

    try:
        conv = await db.conversations.find_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id,
        })
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid conversation ID")

    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    # Build update
    update_data = {}
    if update.title is not None:
        update_data["title"] = update.title
    if update.status is not None:
        update_data["status"] = update.status

    if not update_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    await db.conversations.update_one(
        {"_id": ObjectId(conversation_id)},
        {"$set": update_data}
    )

    # Return updated conversation
    return await get_conversation(conversation_id, current_user, db)


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: dict = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
):
    """
    Delete a conversation permanently.
    """
    user_id = current_user["_id"]

    try:
        result = await db.conversations.delete_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id,
        })
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid conversation ID")

    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    return {"message": "Conversation deleted", "id": conversation_id}


@router.post("/{conversation_id}/feedback")
async def add_message_feedback(
    conversation_id: str,
    feedback: MessageFeedbackRequest,
    current_user: dict = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
):
    """
    Add feedback (thumbs up/down) to a message.
    """
    user_id = current_user["_id"]

    try:
        conv = await db.conversations.find_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id,
        })
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid conversation ID")

    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    # Find and update the message
    messages = conv.get("messages", [])
    message_found = False

    for i, msg in enumerate(messages):
        if msg.get("id") == feedback.message_id:
            messages[i]["feedback"] = {
                "type": feedback.feedback_type.value,
                "comment": feedback.comment,
                "created_at": datetime.utcnow(),
            }
            message_found = True
            break

    if not message_found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

    await db.conversations.update_one(
        {"_id": ObjectId(conversation_id)},
        {"$set": {"messages": messages}}
    )

    return {
        "message": "Feedback added",
        "message_id": feedback.message_id,
        "feedback_type": feedback.feedback_type.value,
    }


@router.delete("/{conversation_id}/feedback/{message_id}")
async def remove_message_feedback(
    conversation_id: str,
    message_id: str,
    current_user: dict = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
):
    """
    Remove feedback from a message.
    """
    user_id = current_user["_id"]

    try:
        conv = await db.conversations.find_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id,
        })
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid conversation ID")

    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    # Find and remove feedback from the message
    messages = conv.get("messages", [])
    message_found = False

    for i, msg in enumerate(messages):
        if msg.get("id") == message_id:
            if "feedback" in messages[i]:
                del messages[i]["feedback"]
            message_found = True
            break

    if not message_found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

    await db.conversations.update_one(
        {"_id": ObjectId(conversation_id)},
        {"$set": {"messages": messages}}
    )

    return {"message": "Feedback removed", "message_id": message_id}


@router.get("/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    limit: int = Query(50, ge=1, le=200),
    before: Optional[str] = Query(None, description="Get messages before this message ID"),
    current_user: dict = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
):
    """
    Get messages from a conversation with pagination.

    Useful for loading older messages in long conversations.
    """
    user_id = current_user["_id"]

    try:
        conv = await db.conversations.find_one({
            "_id": ObjectId(conversation_id),
            "user_id": user_id,
        }, {"messages": 1})
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid conversation ID")

    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    messages = conv.get("messages", [])

    # If before is specified, get messages before that point
    if before:
        before_idx = None
        for i, msg in enumerate(messages):
            if msg.get("id") == before:
                before_idx = i
                break

        if before_idx is not None:
            messages = messages[max(0, before_idx - limit):before_idx]
        else:
            messages = messages[-limit:]
    else:
        messages = messages[-limit:]

    return {
        "messages": messages,
        "total": len(conv.get("messages", [])),
        "has_more": len(messages) < len(conv.get("messages", [])),
    }
