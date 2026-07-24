"""
LiteLLM Integration Tests

Tests for:
- Tool conversion (MCP to LiteLLM format)
- Provider utility functions
- Chat completion (with mocking)
- Tool execution flow
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from dataclasses import dataclass
from typing import Dict, Any, List


# Test data classes
@dataclass
class MockMCPToolParam:
    """Mock MCP tool parameter."""
    type: str
    description: str
    required: bool = True


@dataclass
class MockMCPTool:
    """Mock MCP tool for testing."""
    name: str
    description: str
    parameters: Dict[str, MockMCPToolParam]


# ============================================================================
# Unit Tests - Tool Conversion
# ============================================================================

class TestMCPToolConversion:
    """Tests for MCP tool to LiteLLM format conversion."""

    def test_basic_tool_conversion(self):
        """Test converting a basic MCP tool to LiteLLM format."""
        from app.agents.litellm_providers import mcp_tool_to_litellm_tool

        mcp_tool = MockMCPTool(
            name="get_weather",
            description="Get current weather for a city",
            parameters={
                "city": MockMCPToolParam(
                    type="string",
                    description="City name",
                    required=True
                ),
                "units": MockMCPToolParam(
                    type="string",
                    description="Temperature units",
                    required=False
                )
            }
        )

        result = mcp_tool_to_litellm_tool(mcp_tool)

        assert result["type"] == "function"
        assert result["function"]["name"] == "get_weather"
        assert result["function"]["description"] == "Get current weather for a city"
        assert "parameters" in result["function"]
        assert result["function"]["parameters"]["type"] == "object"
        assert "city" in result["function"]["parameters"]["properties"]
        assert "units" in result["function"]["parameters"]["properties"]
        assert "city" in result["function"]["parameters"]["required"]
        assert "units" not in result["function"]["parameters"]["required"]

    def test_tool_with_no_parameters(self):
        """Test converting a tool with no parameters."""
        from app.agents.litellm_providers import mcp_tool_to_litellm_tool

        mcp_tool = MockMCPTool(
            name="get_time",
            description="Get current time",
            parameters={}
        )

        result = mcp_tool_to_litellm_tool(mcp_tool)

        assert result["function"]["name"] == "get_time"
        assert result["function"]["parameters"]["properties"] == {}
        assert result["function"]["parameters"]["required"] == []

    def test_tool_with_all_required_parameters(self):
        """Test converting a tool where all parameters are required."""
        from app.agents.litellm_providers import mcp_tool_to_litellm_tool

        mcp_tool = MockMCPTool(
            name="search",
            description="Search documents",
            parameters={
                "query": MockMCPToolParam(type="string", description="Search query", required=True),
                "limit": MockMCPToolParam(type="integer", description="Max results", required=True)
            }
        )

        result = mcp_tool_to_litellm_tool(mcp_tool)

        assert len(result["function"]["parameters"]["required"]) == 2
        assert "query" in result["function"]["parameters"]["required"]
        assert "limit" in result["function"]["parameters"]["required"]


# ============================================================================
# Unit Tests - Provider Utilities
# ============================================================================

class TestProviderUtilities:
    """Tests for provider utility functions."""

    def test_get_model_string_openai(self):
        """Test model string generation for OpenAI."""
        from app.agents.litellm_providers import get_model_string

        result = get_model_string("openai", "gpt-4")
        assert result == "gpt-4"

        result = get_model_string("openai", "gpt-4-turbo")
        assert result == "gpt-4-turbo"

    def test_get_model_string_anthropic(self):
        """Test model string generation for Anthropic."""
        from app.agents.litellm_providers import get_model_string

        result = get_model_string("anthropic", "claude-3-opus-20240229")
        assert result == "claude-3-opus-20240229"

    def test_get_model_string_ollama(self):
        """Test model string generation for Ollama."""
        from app.agents.litellm_providers import get_model_string

        result = get_model_string("ollama", "llama2")
        assert result == "ollama/llama2"

    def test_get_model_string_azure(self):
        """Test model string generation for Azure."""
        from app.agents.litellm_providers import get_model_string

        result = get_model_string("azure", "gpt-4")
        assert result == "azure/gpt-4"

    def test_get_model_string_unknown_provider(self):
        """Test model string generation for unknown provider."""
        from app.agents.litellm_providers import get_model_string

        result = get_model_string("custom_provider", "custom_model")
        assert result == "custom_provider/custom_model"

    def test_supports_tools_known_providers(self):
        """Test tools support check for known providers."""
        from app.agents.litellm_providers import supports_tools

        # Known providers that support tools should return True
        assert supports_tools("openai", "gpt-4") == True
        assert supports_tools("anthropic", "claude-3-opus-20240229") == True

    def test_list_supported_providers(self):
        """Test listing supported providers."""
        from app.agents.litellm_providers import list_supported_providers

        providers = list_supported_providers()
        assert isinstance(providers, list)
        assert len(providers) > 0
        # LiteLLM supports many providers
        assert "openai" in providers or len(providers) > 10


# ============================================================================
# Unit Tests - Agent Events
# ============================================================================

class TestAgentEvents:
    """Tests for agent event types."""

    def test_chunk_event(self):
        """Test creating a chunk event."""
        from app.agents.events import AgentEvent, AgentEventType

        event = AgentEvent.chunk("Hello world")

        assert event.type == AgentEventType.CHUNK
        assert event.content == "Hello world"

    def test_tool_call_start_event(self):
        """Test creating a tool call start event."""
        from app.agents.events import AgentEvent, AgentEventType

        event = AgentEvent.tool_call_start(
            tool_name="get_weather",
            arguments={"city": "London"},
            tool_call_id="call_123"
        )

        assert event.type == AgentEventType.TOOL_CALL_START
        assert event.tool_name == "get_weather"
        assert event.tool_arguments == {"city": "London"}
        assert event.tool_call_id == "call_123"

    def test_tool_call_end_event(self):
        """Test creating a tool call end event."""
        from app.agents.events import AgentEvent, AgentEventType

        event = AgentEvent.tool_call_end(
            tool_name="get_weather",
            result={"temp": 20, "condition": "sunny"},
            tool_call_id="call_123"
        )

        assert event.type == AgentEventType.TOOL_CALL_END
        assert event.tool_name == "get_weather"
        assert event.tool_result == {"temp": 20, "condition": "sunny"}

    def test_error_event(self):
        """Test creating an error event."""
        from app.agents.events import AgentEvent, AgentEventType

        event = AgentEvent.error("Something went wrong")

        assert event.type == AgentEventType.ERROR
        assert event.error == "Something went wrong"

    def test_event_to_dict(self):
        """Test converting event to dictionary."""
        from app.agents.events import AgentEvent

        event = AgentEvent.tool_call_start(
            tool_name="search",
            arguments={"query": "test"},
            tool_call_id="call_456"
        )

        result = event.to_dict()

        assert result["type"] == "tool_call_start"
        assert result["tool_name"] == "search"
        assert result["tool_arguments"] == {"query": "test"}
        assert result["tool_call_id"] == "call_456"

    def test_event_to_dict_truncates_long_results(self):
        """Test that to_dict truncates long tool results."""
        from app.agents.events import AgentEvent

        long_result = "x" * 2000

        event = AgentEvent.tool_call_end(
            tool_name="search",
            result=long_result,
            tool_call_id="call_789"
        )

        result = event.to_dict()

        # Should be truncated with ellipsis
        assert len(result["tool_result"]) < len(long_result)
        assert "truncated" in result["tool_result"]


# ============================================================================
# Integration Tests - Chat Completion (Mocked)
# ============================================================================

class TestChatCompletionMocked:
    """Integration tests for chat completion with mocked LiteLLM."""

    @pytest.mark.asyncio
    async def test_chat_completion_basic(self):
        """Test basic chat completion."""
        from app.agents.litellm_providers import chat_completion

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Hello! How can I help you?"
        mock_response.choices[0].message.tool_calls = None

        with patch("litellm.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response

            response = await chat_completion(
                provider="openai",
                model="gpt-4",
                messages=[{"role": "user", "content": "Hello"}],
                temperature=0.7
            )

            assert response.choices[0].message.content == "Hello! How can I help you?"
            mock_acompletion.assert_called_once()

    @pytest.mark.asyncio
    async def test_chat_completion_with_tools(self):
        """Test chat completion with tools."""
        from app.agents.litellm_providers import chat_completion

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = ""
        mock_tool_call = MagicMock()
        mock_tool_call.id = "call_123"
        mock_tool_call.function.name = "get_weather"
        mock_tool_call.function.arguments = '{"city": "London"}'
        mock_response.choices[0].message.tool_calls = [mock_tool_call]

        tools = [{
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "Get weather",
                "parameters": {"type": "object", "properties": {}}
            }
        }]

        with patch("litellm.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response

            response = await chat_completion(
                provider="openai",
                model="gpt-4",
                messages=[{"role": "user", "content": "What's the weather?"}],
                tools=tools
            )

            assert len(response.choices[0].message.tool_calls) == 1
            assert response.choices[0].message.tool_calls[0].function.name == "get_weather"


# ============================================================================
# Integration Tests - Tool Execution Flow (Mocked)
# ============================================================================

class TestToolExecutionFlow:
    """Tests for the complete tool execution flow."""

    @pytest.mark.asyncio
    async def test_execute_with_tools_single_call(self):
        """Test tool execution with a single tool call."""
        from app.agents.litellm_providers import execute_with_tools, ToolCallEvent

        # First response: tool call
        mock_tool_response = MagicMock()
        mock_tool_response.choices = [MagicMock()]
        mock_tool_response.choices[0].message.content = ""
        mock_tool_call = MagicMock()
        mock_tool_call.id = "call_123"
        mock_tool_call.function.name = "get_weather"
        mock_tool_call.function.arguments = '{"city": "London"}'
        mock_tool_response.choices[0].message.tool_calls = [mock_tool_call]

        # Second response: final answer
        mock_final_response = MagicMock()
        mock_final_response.choices = [MagicMock()]
        mock_final_response.choices[0].message.content = "The weather in London is sunny."
        mock_final_response.choices[0].message.tool_calls = None

        call_count = 0

        async def mock_acompletion(**kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return mock_tool_response
            return mock_final_response

        # Mock tool executor
        async def mock_tool_executor(name: str, args: dict):
            if name == "get_weather":
                return {"temp": 22, "condition": "sunny"}
            return {"error": "Unknown tool"}

        tools = [MockMCPTool(
            name="get_weather",
            description="Get weather",
            parameters={"city": MockMCPToolParam(type="string", description="City", required=True)}
        )]

        with patch("litellm.acompletion", side_effect=mock_acompletion):
            events = []
            async for event in execute_with_tools(
                provider="openai",
                model="gpt-4",
                messages=[{"role": "user", "content": "Weather in London?"}],
                tools=tools,
                tool_executor=mock_tool_executor
            ):
                events.append(event)

            # Should have: tool_call, tool_result, content
            event_types = [e.type for e in events]
            assert "tool_call" in event_types
            assert "tool_result" in event_types
            assert "content" in event_types

            # Check content
            content_event = next(e for e in events if e.type == "content")
            assert "sunny" in content_event.content.lower() or "London" in content_event.content

    @pytest.mark.asyncio
    async def test_execute_with_tools_no_tools_needed(self):
        """Test execution when no tools are called."""
        from app.agents.litellm_providers import execute_with_tools

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "I can help with that!"
        mock_response.choices[0].message.tool_calls = None

        async def mock_tool_executor(name: str, args: dict):
            return {}

        tools = [MockMCPTool(
            name="get_weather",
            description="Get weather",
            parameters={}
        )]

        with patch("litellm.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response

            events = []
            async for event in execute_with_tools(
                provider="openai",
                model="gpt-4",
                messages=[{"role": "user", "content": "Hello"}],
                tools=tools,
                tool_executor=mock_tool_executor
            ):
                events.append(event)

            # Should only have content event
            assert len(events) == 1
            assert events[0].type == "content"
            assert events[0].content == "I can help with that!"


# ============================================================================
# Integration Tests - Router Configuration
# ============================================================================

class TestRouterConfiguration:
    """Tests for LiteLLM router configuration."""

    def test_get_default_router_config_with_keys(self):
        """Test default router config generation with API keys."""
        from app.agents.litellm_providers import get_default_router_config

        # Config should include models for configured providers
        config = get_default_router_config()

        assert "model_list" in config
        assert "fallbacks" in config
        assert "routing_strategy" in config
        assert "num_retries" in config

    def test_configure_router(self):
        """Test router configuration."""
        from app.agents.litellm_providers import configure_router, get_router

        model_configs = [{
            "model_name": "test-model",
            "litellm_params": {
                "model": "gpt-4",
                "api_key": "test-key"
            }
        }]

        router = configure_router(
            model_configs=model_configs,
            routing_strategy="simple-shuffle",
            num_retries=2
        )

        assert router is not None
        assert get_router() is router


# ============================================================================
# Integration Tests - Usage Context
# ============================================================================

class TestUsageContext:
    """Tests for usage context in completions."""

    @pytest.mark.asyncio
    async def test_usage_context_passed_to_completion(self):
        """Test that usage context is passed to completion call."""
        from app.agents.litellm_providers import chat_completion

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Response"
        mock_response.choices[0].message.tool_calls = None

        with patch("litellm.acompletion", new_callable=AsyncMock) as mock_acompletion:
            mock_acompletion.return_value = mock_response

            usage_context = {
                "org_id": "org_123",
                "user_id": "user_456",
                "agent_id": "agent_789",
                "usage_type": "agent"
            }

            await chat_completion(
                provider="openai",
                model="gpt-4",
                messages=[{"role": "user", "content": "Test"}],
                usage_context=usage_context
            )

            # Check that usage context was passed via metadata
            call_kwargs = mock_acompletion.call_args.kwargs
            metadata = call_kwargs.get("metadata", {})
            assert metadata.get("usage_org_id") == "org_123"
            assert metadata.get("usage_user_id") == "user_456"
            assert metadata.get("usage_agent_id") == "agent_789"
            assert metadata.get("usage_type") == "agent"


# ============================================================================
# Integration Tests - API Routes (Mocked)
# ============================================================================

class TestLLMAPIRoutes:
    """Tests for LLM API routes."""

    @pytest.mark.asyncio
    async def test_list_providers_route(self):
        """Test the list providers endpoint."""
        from fastapi.testclient import TestClient
        from unittest.mock import patch
        import litellm

        # Mock litellm.provider_list
        with patch.object(litellm, 'provider_list', ['openai', 'anthropic', 'ollama']):
            from app.api.routes.llm import router
            from fastapi import FastAPI

            app = FastAPI()
            app.include_router(router)

            client = TestClient(app)
            response = client.get("/api/llm/providers")

            assert response.status_code == 200
            data = response.json()
            assert "providers" in data
            assert "configured" in data

    @pytest.mark.asyncio
    async def test_health_route(self):
        """Test the LLM health endpoint."""
        from fastapi.testclient import TestClient
        from unittest.mock import patch
        import litellm

        with patch.object(litellm, 'provider_list', ['openai']):
            with patch.object(litellm, 'version', '1.0.0'):
                from app.api.routes.llm import router
                from fastapi import FastAPI

                app = FastAPI()
                app.include_router(router)

                client = TestClient(app)
                response = client.get("/api/llm/health")

                assert response.status_code == 200
                data = response.json()
                assert data["status"] == "ok"
