"""
Agent runtime using LangGraph.

Executes agents with:
- Variable interpolation in prompts
- Model provider selection
- Tool execution (MCP servers)
- State management
- Streaming support
"""
import logging
from typing import AsyncIterator, Dict, Any, List, Optional, Callable
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from langchain.tools import StructuredTool
from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from app.agents.providers import get_model_provider, stream_chat_response, get_chat_response
from app.variables.service import VariableService
from app.variables.interpolation import VariableInterpolator
from app.models.conversation import Message
from app.mcp.client import mcp_manager, MCPClient
from app.mcp.models import MCPServerConfig
from app.rag.service import get_rag_service
from app.services.provider_credentials import get_provider_credentials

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
        self._mcp_clients: Dict[str, MCPClient] = {}

    async def _initialize_mcp_tools(self, agent: Dict[str, Any]) -> List[StructuredTool]:
        """
        Initialize MCP tools for an agent.

        Supports both STDIO and HTTP transport types:
        - STDIO: Spawns subprocess using command/args/env/cwd
        - HTTP: Connects to remote server using url/headers/timeout

        Args:
            agent: Agent document from MongoDB

        Returns:
            List of LangChain StructuredTool objects
        """
        tools = []
        agent_tools_config = agent.get("tools", [])

        for tool_config in agent_tools_config:
            tool_type = tool_config.get("type")

            # Only handle MCP servers
            if tool_type != "mcp_server":
                logger.warning(f"Unsupported tool type: {tool_type}")
                continue

            tool_name = tool_config.get("name")
            server_config_dict = tool_config.get("config", {})

            try:
                # Build MCPServerConfig from stored config
                # The config may have either STDIO or HTTP fields
                config_data = {"name": tool_name}

                # Check for STDIO transport (command-based)
                if "command" in server_config_dict:
                    config_data["transport"] = "stdio"
                    config_data["command"] = server_config_dict.get("command")
                    config_data["args"] = server_config_dict.get("args", [])
                    if "env" in server_config_dict:
                        config_data["env"] = server_config_dict["env"]
                    if "cwd" in server_config_dict:
                        config_data["cwd"] = server_config_dict["cwd"]
                # Check for HTTP transport (url-based)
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

                # Create server config
                server_config = MCPServerConfig(**config_data)

                # Get or create MCP client
                mcp_client = mcp_manager.get_client(tool_name, server_config)

                # Discover tools from server
                mcp_tools = await mcp_client.discover_tools()
                logger.info(f"Discovered {len(mcp_tools)} tools from MCP server: {tool_name} ({server_config.transport})")

                # Create LangChain tools for each MCP tool
                for mcp_tool in mcp_tools:
                    # Create async function that calls the MCP tool
                    # Use default args to capture current values in closure
                    async def call_mcp_tool(
                        client=mcp_client,
                        tool_name=mcp_tool.name,
                        **kwargs
                    ):
                        """Call MCP tool with parameters."""
                        result = await client.call_tool(tool_name, kwargs)
                        # Handle different result formats
                        if isinstance(result, dict):
                            return result.get("data", result)
                        return result

                    # Create StructuredTool
                    langchain_tool = StructuredTool.from_function(
                        coroutine=call_mcp_tool,
                        name=mcp_tool.name,
                        description=mcp_tool.description,
                        return_direct=False
                    )

                    tools.append(langchain_tool)

            except Exception as e:
                logger.error(f"Failed to initialize MCP server '{tool_name}': {e}")
                # Continue with other tools even if one fails

        return tools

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
                # Yield the complete result
                async def stream_result():
                    yield result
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

        # Get model provider
        model_config = agent.get("model_config", {})
        provider = model_config.get("provider", "openai")
        model_name = model_config.get("model", "gpt-4-turbo-preview")
        temperature = model_config.get("temperature", 0.7)
        max_tokens = model_config.get("max_tokens")

        try:
            workspace_id = None
            if runtime_context and runtime_context.get("workspace_id"):
                workspace_id = runtime_context.get("workspace_id")

            credentials = await get_provider_credentials(self.db, org_id, workspace_id)

            model = get_model_provider(
                provider=provider,
                model=model_name,
                temperature=temperature,
                max_tokens=max_tokens,
                streaming=streaming,
                credentials=credentials.get(provider)
            )
        except Exception as e:
            logger.error(f"Failed to initialize model provider: {e}")
            raise ValueError(f"Model provider error: {str(e)}")

        # Check if agent has tools
        tool_use_config = agent.get("tool_use_config", {})
        tools_enabled = tool_use_config.get("enabled", True)
        allowlist = tool_use_config.get("allowlist", [])

        agent_tools_config = agent.get("tools", [])
        if tools_enabled and allowlist:
            agent_tools_config = [tool for tool in agent_tools_config if tool.get("name") in allowlist]

        if tools_enabled and agent_tools_config:
            # Initialize MCP tools
            tools = await self._initialize_mcp_tools(agent)

            if tools:
                logger.info(f"Agent has {len(tools)} tools available")
                # Use agent executor with tools
                return await self._execute_with_tools(
                    model, messages, tools, streaming
                )

        # Execute without tools (direct chat)
        if streaming:
            return self._stream_response(model, messages)
        else:
            return await get_chat_response(model, messages)

    async def _execute_with_tools(
        self,
        model,
        messages: List[Dict[str, str]],
        tools: List[StructuredTool],
        streaming: bool = False
    ) -> AsyncIterator[str] | str:
        """
        Execute agent with tool support using LangChain agent executor.

        Args:
            model: LangChain chat model
            messages: Chat messages
            tools: List of tools
            streaming: Enable streaming (simplified for tools)

        Returns:
            Agent response (streaming not fully supported with tools yet)
        """
        try:
            # Extract system message and chat history
            system_message = None
            chat_history = []

            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                elif msg["role"] in ["user", "assistant"]:
                    chat_history.append(msg)

            # Build prompt template for agent
            prompt_messages = []
            if system_message:
                prompt_messages.append(("system", system_message))

            prompt_messages.extend([
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ])

            prompt = ChatPromptTemplate.from_messages(prompt_messages)

            # Create OpenAI functions agent
            agent = create_openai_functions_agent(model, tools, prompt)

            # Create agent executor
            agent_executor = AgentExecutor(
                agent=agent,
                tools=tools,
                verbose=True,
                handle_parsing_errors=True,
                max_iterations=10
            )

            # Convert chat history to LangChain messages
            langchain_history = []
            for msg in chat_history[:-1]:  # Exclude last message (current input)
                if msg["role"] == "user":
                    langchain_history.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    langchain_history.append(AIMessage(content=msg["content"]))

            # Get current user input
            current_input = chat_history[-1]["content"] if chat_history else ""

            # Execute agent
            logger.info("Executing agent with tools...")
            result = await agent_executor.ainvoke({
                "input": current_input,
                "chat_history": langchain_history
            })

            # Extract output
            output = result.get("output", "")
            logger.info(f"Agent execution completed with tools")

            # For now, return full output (streaming with tools is complex)
            if streaming:
                # Simulate streaming by yielding output
                async def stream_output():
                    yield output
                return stream_output()
            else:
                return output

        except Exception as e:
            logger.error(f"Error executing agent with tools: {e}")
            raise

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
