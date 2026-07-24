"""
Agent runtime using LiteLLM.

Executes agents with:
- Variable interpolation in prompts
- Model provider selection (100+ providers via LiteLLM)
- Tool execution (MCP servers)
- State management
- Streaming support
"""
import logging
from typing import AsyncIterator, Dict, Any, List, Optional
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.agents.litellm_providers import (
    chat_completion as litellm_chat_completion,
    stream_chat_completion as litellm_stream_completion,
    execute_with_tools as litellm_execute_with_tools,
    mcp_tool_to_litellm_tool,
    ToolCallEvent
)
from app.agents.events import AgentEvent, AgentEventType
from app.variables.service import VariableService
from app.variables.interpolation import VariableInterpolator
from app.models.conversation import Message
from app.mcp.client import mcp_manager, MCPClient
from app.mcp.models import MCPServerConfig
from app.rag.service import get_rag_service
from app.services.provider_credentials import get_provider_credentials
from app.config import settings

logger = logging.getLogger(__name__)


class AgentRuntime:
    """
    Runtime for executing agents with variable resolution and streaming.

    Handles the complete agent execution flow:
    1. Load agent configuration
    2. Build variable context
    3. Interpolate system prompt
    4. Execute with model provider (LiteLLM)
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
        self._mcp_clients: Dict[str, MCPClient] = {}

    async def _get_mcp_clients_and_tools(
        self,
        agent: Dict[str, Any]
    ) -> tuple[Dict[str, MCPClient], list]:
        """
        Get MCP clients and their raw tools for LiteLLM execution.

        Args:
            agent: Agent document from MongoDB

        Returns:
            Tuple of (mcp_clients dict, list of MCPTool objects)
        """
        mcp_clients: Dict[str, MCPClient] = {}
        all_tools = []
        agent_tools_config = agent.get("tools", [])

        for tool_config in agent_tools_config:
            tool_type = tool_config.get("type")

            if tool_type != "mcp_server":
                continue

            tool_name = tool_config.get("name")
            server_config_dict = tool_config.get("config", {})

            try:
                config_data = {"name": tool_name}

                if "command" in server_config_dict:
                    config_data["transport"] = "stdio"
                    config_data["command"] = server_config_dict.get("command")
                    config_data["args"] = server_config_dict.get("args", [])
                    if "env" in server_config_dict:
                        config_data["env"] = server_config_dict["env"]
                    if "cwd" in server_config_dict:
                        config_data["cwd"] = server_config_dict["cwd"]
                elif "url" in server_config_dict:
                    config_data["transport"] = "http"
                    config_data["url"] = server_config_dict.get("url")
                    if "headers" in server_config_dict:
                        config_data["headers"] = server_config_dict["headers"]
                    if "timeout" in server_config_dict:
                        config_data["timeout"] = server_config_dict["timeout"]
                else:
                    logger.error(f"Invalid MCP config for '{tool_name}': missing 'command' or 'url'")
                    continue

                server_config = MCPServerConfig(**config_data)
                mcp_client = mcp_manager.get_client(tool_name, server_config)
                mcp_clients[tool_name] = mcp_client

                # Discover tools
                mcp_tools = await mcp_client.discover_tools()
                all_tools.extend(mcp_tools)
                logger.info(f"Discovered {len(mcp_tools)} tools from MCP server: {tool_name}")

            except Exception as e:
                logger.error(f"Failed to initialize MCP server '{tool_name}': {e}")

        return mcp_clients, all_tools

    async def execute_agent(
        self,
        agent_id: str,
        user_id: str,
        user_message: str,
        conversation_id: Optional[str] = None,
        conversation_history: Optional[List[Message]] = None,
        runtime_context: Optional[Dict[str, Any]] = None,
        streaming: bool = True
    ) -> AsyncIterator[AgentEvent] | str:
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
            AgentEvent objects (if streaming=True)

        Returns:
            Complete response string (if streaming=False)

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

        # Check if this is a workflow agent
        if agent.get("type") == "workflow":
            # Delegate to workflow engine
            from app.workflows.engine import get_workflow_engine

            workflow_engine = get_workflow_engine(self.db)
            result = await workflow_engine.execute_workflow(
                workflow_agent_id=agent_id,
                user_id=user_id,
                user_message=user_message,
                conversation_id=conversation_id or "",
                conversation_history=conversation_history or [],
                initial_context=runtime_context
            )

            # Return based on streaming mode
            if streaming:
                async def stream_result():
                    yield AgentEvent.chunk(result)
                return stream_result()
            else:
                return result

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

        # RAG: Retrieve relevant context if enabled
        rag_context = ""
        if agent.get("rag_enabled", False):
            logger.info("RAG enabled - retrieving relevant context")
            try:
                rag_service = get_rag_service()

                # Get document IDs for this agent
                document_ids = agent.get("document_ids", [])
                document_ids = [str(doc_id) for doc_id in document_ids if doc_id]

                if document_ids:
                    # Retrieve relevant chunks
                    results = await rag_service.retrieve_context(
                        query=user_message,
                        agent_id=agent_id,
                        document_ids=document_ids,
                        top_k=5,
                        score_threshold=0.3
                    )

                    # Format context
                    rag_context = rag_service.format_context(results, max_length=4000)

                    if rag_context:
                        logger.info(f"Retrieved RAG context ({len(rag_context)} chars)")
                else:
                    logger.warning("RAG enabled but no documents assigned to agent")

            except Exception as e:
                logger.error(f"RAG retrieval failed: {e}")
                # Continue without RAG context rather than failing

        # Build messages
        messages = []

        memory_config = agent.get("memory_config", {})
        include_system = memory_config.get("include_system", True)
        window_size = memory_config.get("window_size", 10)

        # Add system prompt (with RAG context if available)
        if system_prompt and include_system:
            full_system_prompt = system_prompt
            if rag_context:
                full_system_prompt = f"{system_prompt}\n\n{rag_context}"

            messages.append({
                "role": "system",
                "content": full_system_prompt
            })

        # Add conversation history
        if conversation_history:
            for msg in conversation_history[-window_size:]:
                messages.append({
                    "role": msg.role,
                    "content": msg.content
                })

        # Add current user message
        messages.append({
            "role": "user",
            "content": user_message
        })

        # Get model configuration
        model_config = agent.get("model_config", {})
        provider = model_config.get("provider", "openai")
        model_name = model_config.get("model", "gpt-4-turbo-preview")
        temperature = model_config.get("temperature", 0.7)
        max_tokens = model_config.get("max_tokens")

        # Get credentials
        workspace_id = None
        if runtime_context and runtime_context.get("workspace_id"):
            workspace_id = runtime_context.get("workspace_id")
        credentials = await get_provider_credentials(self.db, org_id, workspace_id)
        provider_credentials = credentials.get(provider)

        # Check if agent has tools
        tool_use_config = agent.get("tool_use_config", {})
        tools_enabled = tool_use_config.get("enabled", True)
        allowlist = tool_use_config.get("allowlist", [])

        agent_tools_config = agent.get("tools", [])
        if tools_enabled and allowlist:
            agent_tools_config = [tool for tool in agent_tools_config if tool.get("name") in allowlist]

        logger.info(f"Using LiteLLM for agent execution (provider={provider}, model={model_name})")

        # Build usage tracking context
        usage_context = {
            "org_id": org_id,
            "user_id": user_id,
            "agent_id": agent_id,
            "conversation_id": conversation_id,
            "usage_type": "agent"
        }

        if tools_enabled and agent_tools_config:
            # Get MCP clients and tools for LiteLLM
            mcp_clients, mcp_tools = await self._get_mcp_clients_and_tools(agent)

            if mcp_tools:
                logger.info(f"Agent has {len(mcp_tools)} tools available")
                return self._execute_with_tools_litellm(
                    provider=provider,
                    model=model_name,
                    messages=messages,
                    mcp_tools=mcp_tools,
                    mcp_clients=mcp_clients,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    credentials=provider_credentials,
                    streaming=streaming,
                    usage_context=usage_context
                )

        # Execute without tools using LiteLLM
        if streaming:
            return self._stream_response_litellm(
                provider=provider,
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                credentials=provider_credentials,
                usage_context=usage_context
            )
        else:
            response = await litellm_chat_completion(
                provider=provider,
                model=model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                credentials=provider_credentials,
                usage_context=usage_context
            )
            return response.choices[0].message.content

    async def _execute_with_tools_litellm(
        self,
        provider: str,
        model: str,
        messages: List[Dict[str, str]],
        mcp_tools: List,
        mcp_clients: Dict[str, MCPClient],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        credentials: Optional[Dict[str, Any]] = None,
        streaming: bool = True,
        usage_context: Optional[Dict[str, Any]] = None,
        emit_tool_events: bool = True
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute agent with tools using LiteLLM native tool calling.

        Args:
            provider: Model provider name
            model: Model name
            messages: Chat messages
            mcp_tools: List of MCP tool objects
            mcp_clients: Dict of MCP clients keyed by server name
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            credentials: Optional API credentials
            streaming: Enable streaming mode
            usage_context: Optional dict for usage tracking
            emit_tool_events: Whether to emit tool_call events (default True)

        Yields:
            AgentEvent objects for content chunks and tool execution
        """
        # Build tool executor function
        async def tool_executor(tool_name: str, arguments: Dict[str, Any]) -> Any:
            """Execute an MCP tool by name."""
            # Find the right client for this tool
            for client in mcp_clients.values():
                try:
                    tools = await client.discover_tools()
                    tool_names = [t.name for t in tools]
                except Exception as e:
                    logger.warning(f"Error discovering tools in client: {e}")
                    continue

                if tool_name in tool_names:
                    try:
                        logger.info(f"Executing MCP tool: {tool_name}({arguments})")
                        result = await client.call_tool(tool_name, arguments)
                        return result
                    except Exception as e:
                        logger.error(f"MCP tool execution failed: {tool_name} - {e}")
                        return {"error": f"Tool '{tool_name}' failed: {str(e)}"}

            return {"error": f"Tool '{tool_name}' not found in any MCP server"}

        # Execute with LiteLLM tool calling loop
        async for event in litellm_execute_with_tools(
            provider=provider,
            model=model,
            messages=messages,
            tools=mcp_tools,
            tool_executor=tool_executor,
            temperature=temperature,
            max_tokens=max_tokens,
            credentials=credentials,
            max_iterations=10,
            usage_context=usage_context
        ):
            if event.type == "content":
                # Final content - yield as chunk event
                yield AgentEvent.chunk(event.content)
            elif event.type == "tool_call":
                # Yield tool call start event for UI visibility
                logger.info(f"Tool call: {event.tool_name}({event.arguments})")
                if emit_tool_events:
                    yield AgentEvent.tool_call_start(
                        tool_name=event.tool_name,
                        arguments=event.arguments or {},
                        tool_call_id=event.tool_call_id
                    )
            elif event.type == "tool_result":
                # Yield tool result event for UI visibility
                logger.debug(f"Tool result for {event.tool_name}: {event.result[:100] if event.result else 'None'}...")
                if emit_tool_events:
                    yield AgentEvent.tool_call_end(
                        tool_name=event.tool_name,
                        result=event.result,
                        tool_call_id=event.tool_call_id
                    )

    async def _stream_response_litellm(
        self,
        provider: str,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        credentials: Optional[Dict[str, Any]] = None,
        usage_context: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[AgentEvent]:
        """
        Stream response from model using LiteLLM.

        Args:
            provider: Model provider name
            model: Model name
            messages: Chat messages
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            credentials: Optional API credentials
            usage_context: Optional dict for usage tracking

        Yields:
            AgentEvent objects with content chunks
        """
        try:
            async for token in litellm_stream_completion(
                provider=provider,
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                credentials=credentials,
                usage_context=usage_context
            ):
                yield AgentEvent.chunk(token)
        except Exception as e:
            logger.error(f"Error during LiteLLM streaming: {e}")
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
        content: str,
        message_id: Optional[str] = None
    ) -> str:
        """
        Add message to conversation.

        Args:
            conversation_id: Conversation ID
            role: Message role ("user" or "assistant")
            content: Message content
            message_id: Optional message ID (auto-generated if not provided)

        Returns:
            The message ID
        """
        import uuid

        # Generate message ID if not provided
        if not message_id:
            message_id = f"msg_{uuid.uuid4().hex[:12]}"

        message = {
            "id": message_id,
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow()
        }

        # Check if this is the first user message (to auto-generate title)
        update_ops = {
            "$push": {"messages": message},
            "$set": {"last_message_at": datetime.utcnow()}
        }

        # Auto-generate title from first user message
        if role == "user":
            conv = await self.db.conversations.find_one(
                {"_id": ObjectId(conversation_id)},
                {"title": 1, "messages": 1}
            )
            if conv and not conv.get("title") and len(conv.get("messages", [])) == 0:
                # Generate title from first message
                title = content[:50] + "..." if len(content) > 50 else content
                # Clean up title (first sentence or truncate)
                for end in ['. ', '? ', '! ', '\n']:
                    pos = title.find(end)
                    if 0 < pos < 80:
                        title = title[:pos + 1]
                        break
                update_ops["$set"]["title"] = title

        await self.db.conversations.update_one(
            {"_id": ObjectId(conversation_id)},
            update_ops
        )

        # Index message in ElasticSearch for search
        try:
            from app.utils.database import db_manager
            from app.search.service import get_search_service

            # Get conversation details for indexing
            conv = await self.db.conversations.find_one({"_id": ObjectId(conversation_id)})
            if conv:
                search_service = get_search_service(db_manager.elasticsearch)
                await search_service.index_message(
                    conversation_id=conversation_id,
                    user_id=str(conv["user_id"]),
                    agent_id=str(conv["agent_id"]),
                    role=role,
                    content=content,
                    timestamp=message["timestamp"]
                )
        except Exception as e:
            logger.warning(f"Failed to index message in ElasticSearch: {e}")
            # Don't fail the operation if indexing fails

        logger.debug(f"Added {role} message to conversation {conversation_id}")

        return message_id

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
