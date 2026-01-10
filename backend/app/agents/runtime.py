"""
Agent runtime using LangGraph.

Executes agents with:
- Variable interpolation in prompts
- Model provider selection
- Tool execution (future)
- State management
- Streaming support
"""
import logging
from typing import AsyncIterator, Dict, Any, List, Optional
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.agents.providers import get_model_provider, stream_chat_response, get_chat_response
from app.variables.service import VariableService
from app.variables.interpolation import VariableInterpolator
from app.models.conversation import Message

logger = logging.getLogger(__name__)


class AgentRuntime:
    """
    Runtime for executing agents with variable resolution and streaming.

    Handles the complete agent execution flow:
    1. Load agent configuration
    2. Build variable context
    3. Interpolate system prompt
    4. Execute with model provider
    5. Stream response tokens
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        """
        Initialize agent runtime.

        Args:
            db: MongoDB database instance
        """
        self.db = db
        self.variable_service = VariableService(db)
        self.interpolator = VariableInterpolator()

    async def execute_agent(
        self,
        agent_id: str,
        user_id: str,
        user_message: str,
        conversation_id: Optional[str] = None,
        conversation_history: Optional[List[Message]] = None,
        runtime_context: Optional[Dict[str, Any]] = None,
        streaming: bool = True
    ) -> AsyncIterator[str] | str:
        """
        Execute agent with user message.

        Args:
            agent_id: Agent ID to execute
            user_id: User ID making the request
            user_message: User's message
            conversation_id: Conversation ID (for session variables)
            conversation_history: Previous messages in conversation
            runtime_context: Runtime context variables
            streaming: Enable streaming mode

        Yields:
            Response tokens (if streaming=True)

        Returns:
            Complete response (if streaming=False)

        Raises:
            ValueError: If agent not found or configuration invalid
        """
        # Load agent
        agent = await self.db.agents.find_one({"_id": ObjectId(agent_id)})
        if not agent:
            raise ValueError(f"Agent not found: {agent_id}")

        # Get user and org
        user = await self.db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise ValueError(f"User not found: {user_id}")

        org_id = str(user["org_id"])

        logger.info(f"Executing agent '{agent['name']}' for user {user.get('email')}")

        # Build variable context
        context = await self.variable_service.build_context(
            org_id=org_id,
            agent_id=agent_id,
            user_id=user_id,
            conversation_id=conversation_id,
            runtime_context=runtime_context or {}
        )

        # Validate required variables
        is_valid, missing = await self.variable_service.validate_required_variables(
            agent_id, context
        )
        if not is_valid:
            raise ValueError(f"Missing required variables: {', '.join(missing)}")

        # Interpolate system prompt
        system_prompt_template = agent.get("system_prompt_template", "")
        try:
            system_prompt = self.interpolator.interpolate(
                system_prompt_template,
                context,
                strict=False
            )
            logger.debug(f"Interpolated system prompt ({len(system_prompt)} chars)")
        except Exception as e:
            logger.error(f"Failed to interpolate system prompt: {e}")
            raise ValueError(f"System prompt interpolation error: {str(e)}")

        # Build messages
        messages = []

        # Add system prompt
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })

        # Add conversation history
        if conversation_history:
            for msg in conversation_history[-10:]:  # Last 10 messages
                messages.append({
                    "role": msg.role,
                    "content": msg.content
                })

        # Add current user message
        messages.append({
            "role": "user",
            "content": user_message
        })

        # Get model provider
        model_config = agent.get("model_config", {})
        provider = model_config.get("provider", "openai")
        model_name = model_config.get("model", "gpt-4-turbo-preview")
        temperature = model_config.get("temperature", 0.7)
        max_tokens = model_config.get("max_tokens")

        try:
            model = get_model_provider(
                provider=provider,
                model=model_name,
                temperature=temperature,
                max_tokens=max_tokens,
                streaming=streaming
            )
        except Exception as e:
            logger.error(f"Failed to initialize model provider: {e}")
            raise ValueError(f"Model provider error: {str(e)}")

        # Execute model
        if streaming:
            return self._stream_response(model, messages)
        else:
            return await get_chat_response(model, messages)

    async def _stream_response(
        self,
        model,
        messages: List[Dict[str, str]]
    ) -> AsyncIterator[str]:
        """
        Stream response from model.

        Args:
            model: LangChain chat model
            messages: Chat messages

        Yields:
            Response tokens
        """
        try:
            async for token in stream_chat_response(model, messages):
                yield token
        except Exception as e:
            logger.error(f"Error during streaming: {e}")
            raise

    async def create_or_get_conversation(
        self,
        user_id: str,
        agent_id: str,
        conversation_id: Optional[str] = None
    ) -> str:
        """
        Create new conversation or get existing.

        Args:
            user_id: User ID
            agent_id: Agent ID
            conversation_id: Existing conversation ID (optional)

        Returns:
            Conversation ID
        """
        if conversation_id:
            # Verify conversation exists and user owns it
            conv = await self.db.conversations.find_one({
                "_id": ObjectId(conversation_id),
                "user_id": ObjectId(user_id),
                "agent_id": ObjectId(agent_id)
            })
            if conv:
                return conversation_id

        # Create new conversation
        conversation = {
            "user_id": ObjectId(user_id),
            "agent_id": ObjectId(agent_id),
            "messages": [],
            "status": "active",
            "created_at": datetime.utcnow(),
            "last_message_at": None
        }

        result = await self.db.conversations.insert_one(conversation)
        new_id = str(result.inserted_id)

        logger.info(f"Created new conversation: {new_id}")
        return new_id

    async def add_message_to_conversation(
        self,
        conversation_id: str,
        role: str,
        content: str
    ):
        """
        Add message to conversation.

        Args:
            conversation_id: Conversation ID
            role: Message role ("user" or "assistant")
            content: Message content
        """
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow()
        }

        await self.db.conversations.update_one(
            {"_id": ObjectId(conversation_id)},
            {
                "$push": {"messages": message},
                "$set": {"last_message_at": datetime.utcnow()}
            }
        )

        logger.debug(f"Added {role} message to conversation {conversation_id}")

    async def get_conversation_history(
        self,
        conversation_id: str
    ) -> List[Message]:
        """
        Get conversation message history.

        Args:
            conversation_id: Conversation ID

        Returns:
            List of messages
        """
        conversation = await self.db.conversations.find_one(
            {"_id": ObjectId(conversation_id)}
        )

        if not conversation:
            return []

        messages = conversation.get("messages", [])
        return [Message(**msg) for msg in messages]
