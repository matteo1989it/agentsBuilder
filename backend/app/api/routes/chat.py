"""
WebSocket chat endpoint.

Real-time chat with agents via WebSocket with:
- Token-by-token streaming
- Conversation persistence
- Variable interpolation
- Multi-model support
- Tool execution visibility

WebSocket Protocol:

Client → Server:
{
    "message": "User message",
    "conversation_id": "conv_123" or null for new conversation,
    "runtime_context": {"key": "value"} (optional)
}

Server → Client:
{
    "type": "conversation_started",
    "conversation_id": "conv_123"
}
{
    "type": "chunk",
    "content": "token",
    "conversation_id": "conv_123"
}
{
    "type": "tool_call_start",
    "tool_name": "get_weather",
    "tool_arguments": {"city": "London"},
    "conversation_id": "conv_123"
}
{
    "type": "tool_call_end",
    "tool_name": "get_weather",
    "tool_result": {"temp": 20, "condition": "sunny"},
    "conversation_id": "conv_123"
}
{
    "type": "complete",
    "conversation_id": "conv_123",
    "total_tokens": "..."  (optional)
}
{
    "type": "error",
    "message": "Error description"
}
"""
import logging
import json
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status, Query
from pydantic import BaseModel
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.agents.runtime import AgentRuntime
from app.agents.events import AgentEvent, AgentEventType
from app.agents.litellm_providers import chat_completion, get_model_string
from app.utils.websocket import ws_manager
from app.utils.database import get_mongodb
from app.auth.jwt_verification import verify_token
from app.config import settings
from app.middleware.rate_limit import websocket_rate_limiter

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])


class SuggestionsRequest(BaseModel):
    agent_id: str
    last_user_message: str
    last_assistant_message: str


class SuggestionsResponse(BaseModel):
    suggestions: List[str]


@router.post("/api/chat/suggestions", response_model=SuggestionsResponse)
async def generate_suggestions(
    request: SuggestionsRequest,
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
):
    """
    Generate suggested follow-up questions based on the last exchange.
    Uses a lightweight LLM call to produce 2-3 short follow-up prompts.
    """
    try:
        # Get agent config for model info
        agent = await db.agents.find_one({"_id": ObjectId(request.agent_id)})
        model_config = agent.get("model_config", {}) if agent else {}
        provider = model_config.get("provider", "openai")
        model = model_config.get("model", "gpt-4o-mini")

        response = await chat_completion(
            provider=provider,
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Generate exactly 3 short follow-up questions (max 12 words each) "
                        "that a user might ask next based on the conversation below. "
                        "Return ONLY a JSON array of strings, no other text. "
                        "Questions should be in the same language as the conversation."
                    ),
                },
                {
                    "role": "user",
                    "content": f"User said: {request.last_user_message}\n\nAssistant replied: {request.last_assistant_message}",
                },
            ],
            temperature=1.0,
            max_tokens=200,
        )

        content = response.choices[0].message.content.strip()
        # Parse JSON array from response
        if content.startswith("["):
            suggestions = json.loads(content)
        else:
            # Try to extract JSON array from response
            start = content.find("[")
            end = content.rfind("]") + 1
            if start >= 0 and end > start:
                suggestions = json.loads(content[start:end])
            else:
                suggestions = []

        # Ensure we have strings and limit to 3
        suggestions = [str(s).strip() for s in suggestions if isinstance(s, str)][:3]

        return SuggestionsResponse(suggestions=suggestions)

    except Exception as e:
        logger.warning(f"Failed to generate suggestions: {e}")
        return SuggestionsResponse(suggestions=[])


async def verify_websocket_token(token: str) -> Dict[str, Any]:
    """
    Verify JWT token for WebSocket connection.

    Args:
        token: JWT token from query parameter

    Returns:
        Token payload

    Raises:
        HTTPException: If token invalid
    """
    from app.auth.jwt_verification import get_jwks
    from jose import jwt, JWTError

    try:
        # Get JWKS
        jwks = await get_jwks()

        # Decode header
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        alg = unverified_header.get("alg")

        if not kid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        # Accept the same algorithms as HTTP auth
        supported_algs = {
            "RS256",
            "RS384",
            "RS512",
            "PS256",
            "PS384",
            "PS512",
            "ES256",
            "ES384",
            "ES512",
        }

        if not alg or alg not in supported_algs:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token: unsupported alg '{alg}'"
            )

        # Find key
        key = None
        for jwk in jwks.get("keys", []):
            if jwk.get("kid") == kid:
                key = jwk
                break

        if not key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        # Verify and decode (respect the algorithm declared in the token)
        expected_aud = settings.LOGTO_AUDIENCE or settings.LOGTO_APP_ID
        # Skip at_hash verification for WebSocket tokens since there is no paired access token in the WS query
        decode_options = {
            "verify_signature": True,
            "verify_exp": True,
            "verify_iat": True,
            "verify_at_hash": False,
        }

        if expected_aud:
            payload = jwt.decode(
                token,
                key,
                algorithms=[alg],
                audience=expected_aud,
                options=decode_options,
            )
        else:
            payload = jwt.decode(
                token,
                key,
                algorithms=[alg],
                options=decode_options,
            )

        return payload

    except JWTError as e:
        logger.warning(f"WebSocket JWT verification failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )


async def get_websocket_user(
    token_payload: Dict[str, Any],
    db: AsyncIOMotorDatabase
) -> Dict[str, Any]:
    """
    Get user from token for WebSocket.

    Args:
        token_payload: Decoded JWT payload
        db: MongoDB database

    Returns:
        User document

    Raises:
        HTTPException: If user not found
    """
    logto_user_id = token_payload.get("sub")

    user = await db.users.find_one({"logto_user_id": logto_user_id})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    # Convert ObjectId to string
    user["_id"] = str(user["_id"])
    user["org_id"] = str(user["org_id"])

    return user


@router.websocket("/ws/chat/{agent_id}")
async def chat_websocket(
    websocket: WebSocket,
    agent_id: str,
    token: str = Query(..., description="JWT token for authentication"),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    WebSocket endpoint for real-time chat with an agent.

    Args:
        websocket: WebSocket connection
        agent_id: Agent ID to chat with
        token: JWT authentication token (query parameter)
        db: MongoDB database

    WebSocket Flow:
    1. Client connects with token
    2. Server verifies authentication
    3. Client sends message
    4. Server streams response tokens
    5. Server sends completion message
    6. Repeat from step 3 or close connection
    """
    # Verify authentication
    try:
        token_payload = await verify_websocket_token(token)
        current_user = await get_websocket_user(token_payload, db)
    except HTTPException as e:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason=e.detail)
        return

    user_id = current_user["_id"]
    client_id = f"user:{user_id}"

    # Check WebSocket connection rate limit
    if not websocket_rate_limiter.can_connect(client_id):
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Too many connections"
        )
        return

    # Verify agent access
    try:
        agent = await db.agents.find_one({"_id": ObjectId(agent_id)})
        if not agent:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Agent not found")
            return

        # Check access
        if current_user["role"] != "admin":
            if agent_id not in current_user.get("agent_access", []):
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Access denied")
                return

        # Check org
        if str(agent["org_id"]) != current_user["org_id"]:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Access denied")
            return

    except Exception as e:
        logger.error(f"Error verifying agent access: {e}")
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR, reason="Server error")
        return

    # Accept connection and register with rate limiter
    await ws_manager.connect(websocket, user_id)
    websocket_rate_limiter.register_connection(client_id)

    # Initialize runtime
    runtime = AgentRuntime(db)

    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            logger.debug(f"WS raw message from user {user_id}: {data}")

            print(data)

            try:
                message_data = json.loads(data)
            except json.JSONDecodeError:
                await ws_manager.send_personal_message(
                    {"type": "error", "message": "Invalid JSON"},
                    websocket
                )
                continue

            user_message = message_data.get("message")
            conversation_id = message_data.get("conversation_id")
            runtime_context = message_data.get("runtime_context", {})

            if not user_message:
                await ws_manager.send_personal_message(
                    {"type": "error", "message": "Message is required"},
                    websocket
                )
                continue

            # Check message rate limit
            if not websocket_rate_limiter.can_send_message(client_id):
                await ws_manager.send_personal_message(
                    {"type": "error", "message": "Rate limit exceeded. Please slow down."},
                    websocket
                )
                continue

            logger.info(f"Received message from user {user_id} for agent {agent_id}")

            try:
                # Create or get conversation
                conversation_id = await runtime.create_or_get_conversation(
                    user_id=user_id,
                    agent_id=agent_id,
                    conversation_id=conversation_id
                )

                # Send conversation_started event
                await ws_manager.send_personal_message(
                    {
                        "type": "conversation_started",
                        "conversation_id": conversation_id
                    },
                    websocket
                )

                # Get conversation history
                history = await runtime.get_conversation_history(conversation_id)

                # Add user message to conversation
                await runtime.add_message_to_conversation(
                    conversation_id=conversation_id,
                    role="user",
                    content=user_message
                )

                # Execute agent and stream response
                response_tokens = []

                async for event in await runtime.execute_agent(
                    agent_id=agent_id,
                    user_id=user_id,
                    user_message=user_message,
                    conversation_id=conversation_id,
                    conversation_history=history,
                    runtime_context=runtime_context,
                    streaming=True
                ): # type: ignore
                    # Handle different event types
                    if isinstance(event, AgentEvent):
                        if event.type == AgentEventType.CHUNK:
                            # Send content chunk to client
                            await ws_manager.send_personal_message(
                                {
                                    "type": "chunk",
                                    "content": event.content,
                                    "conversation_id": conversation_id
                                },
                                websocket
                            )
                            # Collect content for final response
                            if event.content:
                                response_tokens.append(event.content)

                        elif event.type == AgentEventType.TOOL_CALL_START:
                            # Send tool call start event
                            await ws_manager.send_personal_message(
                                {
                                    "type": "tool_call_start",
                                    "tool_name": event.tool_name,
                                    "tool_arguments": event.tool_arguments,
                                    "tool_call_id": event.tool_call_id,
                                    "conversation_id": conversation_id
                                },
                                websocket
                            )

                        elif event.type == AgentEventType.TOOL_CALL_END:
                            # Send tool call end event
                            await ws_manager.send_personal_message(
                                {
                                    "type": "tool_call_end",
                                    "tool_name": event.tool_name,
                                    "tool_result": event.tool_result,
                                    "tool_call_id": event.tool_call_id,
                                    "conversation_id": conversation_id
                                },
                                websocket
                            )

                        elif event.type == AgentEventType.THINKING:
                            # Send thinking status
                            await ws_manager.send_personal_message(
                                {
                                    "type": "thinking",
                                    "content": event.content,
                                    "conversation_id": conversation_id
                                },
                                websocket
                            )

                        elif event.type == AgentEventType.ERROR:
                            # Send error event
                            await ws_manager.send_personal_message(
                                {
                                    "type": "error",
                                    "message": event.error,
                                    "conversation_id": conversation_id
                                },
                                websocket
                            )
                    else:
                        # Legacy support: treat as string token
                        token = str(event)
                        await ws_manager.send_personal_message(
                            {
                                "type": "chunk",
                                "content": token,
                                "conversation_id": conversation_id
                            },
                            websocket
                        )
                        response_tokens.append(token)

                # Full response
                full_response = "".join(response_tokens)

                # Add assistant message to conversation
                await runtime.add_message_to_conversation(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=full_response
                )

                # Send completion event
                await ws_manager.send_personal_message(
                    {
                        "type": "complete",
                        "conversation_id": conversation_id
                    },
                    websocket
                )

                logger.info(f"Completed response for conversation {conversation_id}")

            except ValueError as e:
                # Expected errors (missing variables, etc.)
                logger.warning(f"Chat error: {e}")
                await ws_manager.send_personal_message(
                    {"type": "error", "message": str(e)},
                    websocket
                )

            except Exception as e:
                # Unexpected errors
                logger.error(f"Unexpected chat error: {e}", exc_info=True)
                await ws_manager.send_personal_message(
                    {"type": "error", "message": "An error occurred processing your message"},
                    websocket
                )

    except WebSocketDisconnect as e:
        code = getattr(e, "code", None)
        logger.info(f"WebSocket disconnected for user {user_id}. code={code}")
        ws_manager.disconnect(websocket)
        websocket_rate_limiter.unregister_connection(client_id)

    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
        ws_manager.disconnect(websocket)
        websocket_rate_limiter.unregister_connection(client_id)
