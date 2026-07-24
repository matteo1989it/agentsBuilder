"""
LiteLLM-based model providers with unified API, routing, and fallbacks.

Provides a unified interface to 100+ LLM providers through LiteLLM:
- OpenAI, Anthropic, Ollama (current providers)
- Azure, Bedrock, Vertex AI, Groq, etc. (additional)

Features:
- Native tool/function calling
- Streaming support
- Router for load balancing and fallbacks
- Cost tracking
"""
import logging
import json
from typing import AsyncIterator, Dict, Any, List, Optional, Union
from dataclasses import dataclass
import litellm
from litellm import Router

from app.config import settings
from app.mcp.models import MCPTool

logger = logging.getLogger(__name__)

# Global router instance (configured on startup)
_router: Optional[Router] = None


# Provider model string mappings
PROVIDER_PREFIXES = {
    "openai": "",  # OpenAI models don't need prefix
    "anthropic": "",  # Anthropic models work without prefix
    "ollama": "ollama/",
    "azure": "azure/",
    "bedrock": "bedrock/",
    "vertex_ai": "vertex_ai/",
    "groq": "groq/",
    "together_ai": "together_ai/",
    "deepinfra": "deepinfra/",
}


@dataclass
class ToolCallEvent:
    """Event representing a tool call during execution."""
    type: str  # "tool_call", "tool_result", "content"
    tool_name: Optional[str] = None
    arguments: Optional[Dict[str, Any]] = None
    result: Optional[Any] = None
    content: Optional[str] = None
    tool_call_id: Optional[str] = None


def get_model_string(provider: str, model: str) -> str:
    """
    Convert provider/model to LiteLLM model string.

    Args:
        provider: Provider name (openai, anthropic, ollama, etc.)
        model: Model name (e.g., gpt-4, claude-3-opus-20240229, llama2)

    Returns:
        LiteLLM-compatible model string

    Examples:
        >>> get_model_string("openai", "gpt-4") → "gpt-4"
        >>> get_model_string("anthropic", "claude-3-opus-20240229") → "claude-3-opus-20240229"
        >>> get_model_string("ollama", "llama2") → "ollama/llama2"
    """
    prefix = PROVIDER_PREFIXES.get(provider, f"{provider}/")
    return f"{prefix}{model}" if prefix else model


def get_api_key_for_provider(
    provider: str,
    credentials: Optional[Dict[str, Any]] = None
) -> Optional[str]:
    """
    Get API key for a provider.

    Args:
        provider: Provider name
        credentials: Optional org-specific credentials

    Returns:
        API key if available
    """
    # Check org-specific credentials first
    if credentials:
        if "api_key" in credentials:
            return credentials["api_key"]

    # Fall back to environment settings
    if provider == "openai":
        return settings.OPENAI_API_KEY
    elif provider == "anthropic":
        return settings.ANTHROPIC_API_KEY

    return None


def mcp_tool_to_litellm_tool(mcp_tool: MCPTool) -> Dict[str, Any]:
    """
    Convert MCP tool to LiteLLM/OpenAI tool format.

    Args:
        mcp_tool: MCP tool object with name, description, parameters

    Returns:
        OpenAI-compatible tool definition
    """
    # Build parameters schema from MCPTool
    properties = {}
    required = []

    for param_name, param_def in mcp_tool.parameters.items():
        properties[param_name] = {
            "type": param_def.type,
            "description": param_def.description or f"Parameter: {param_name}"
        }
        if param_def.required:
            required.append(param_name)

    return {
        "type": "function",
        "function": {
            "name": mcp_tool.name,
            "description": mcp_tool.description or f"Tool: {mcp_tool.name}",
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required
            }
        }
    }


def supports_tools(provider: str, model: str) -> bool:
    """
    Check if model supports function calling/tools.

    Args:
        provider: Provider name
        model: Model name

    Returns:
        True if model supports tools
    """
    model_string = get_model_string(provider, model)
    try:
        return litellm.supports_function_calling(model=model_string)
    except Exception:
        # Default to True for known providers that support tools
        if provider in ["openai", "anthropic", "azure"]:
            return True
        return False


def supports_parallel_tools(provider: str, model: str) -> bool:
    """
    Check if model supports parallel function calling.

    Args:
        provider: Provider name
        model: Model name

    Returns:
        True if model supports parallel tool calls
    """
    model_string = get_model_string(provider, model)
    try:
        return litellm.supports_parallel_function_calling(model=model_string)
    except Exception:
        return False


async def chat_completion(
    provider: str,
    model: str,
    messages: List[Dict[str, Any]],
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
    tool_choice: Optional[str] = "auto",
    credentials: Optional[Dict[str, Any]] = None,
    # Usage tracking context
    usage_context: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Any:
    """
    Execute chat completion using LiteLLM.

    Args:
        provider: Provider name
        model: Model name
        messages: Chat messages in OpenAI format
        temperature: Sampling temperature (0.0 to 2.0)
        max_tokens: Max tokens to generate
        tools: Optional list of tools (OpenAI format)
        tool_choice: Tool selection mode ("auto", "none", "required")
        credentials: Optional API credentials
        usage_context: Optional dict with org_id, user_id, agent_id, etc. for usage tracking

    Returns:
        LiteLLM completion response

    Raises:
        Exception: If completion fails
    """
    model_string = get_model_string(provider, model)
    api_key = get_api_key_for_provider(provider, credentials)

    params = {
        "model": model_string,
        "messages": messages,
        "temperature": temperature,
    }

    if max_tokens:
        params["max_tokens"] = max_tokens

    if tools:
        params["tools"] = tools
        params["tool_choice"] = tool_choice

    if api_key:
        params["api_key"] = api_key

    # Ollama-specific configuration
    if provider == "ollama":
        params["api_base"] = credentials.get("base_url", settings.OLLAMA_BASE_URL) if credentials else settings.OLLAMA_BASE_URL

    # Add usage tracking context via metadata (not forwarded to provider)
    if usage_context:
        params["metadata"] = {
            "usage_org_id": usage_context.get("org_id"),
            "usage_user_id": usage_context.get("user_id"),
            "usage_agent_id": usage_context.get("agent_id"),
            "usage_conversation_id": usage_context.get("conversation_id"),
            "usage_workflow_id": usage_context.get("workflow_id"),
            "usage_type": usage_context.get("usage_type", "chat"),
        }

    params.update(kwargs)

    logger.debug(f"LiteLLM completion: model={model_string}, tools={len(tools) if tools else 0}")

    response = await litellm.acompletion(**params)
    return response


async def stream_chat_completion(
    provider: str,
    model: str,
    messages: List[Dict[str, Any]],
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    credentials: Optional[Dict[str, Any]] = None,
    usage_context: Optional[Dict[str, Any]] = None,
    **kwargs
) -> AsyncIterator[str]:
    """
    Stream chat completion using LiteLLM.

    Args:
        provider: Provider name
        model: Model name
        messages: Chat messages
        temperature: Sampling temperature
        max_tokens: Max tokens to generate
        credentials: Optional API credentials
        usage_context: Optional dict with org_id, user_id, etc. for usage tracking

    Yields:
        Content tokens as they arrive
    """
    model_string = get_model_string(provider, model)
    api_key = get_api_key_for_provider(provider, credentials)

    params = {
        "model": model_string,
        "messages": messages,
        "temperature": temperature,
        "stream": True,
    }

    if max_tokens:
        params["max_tokens"] = max_tokens

    if api_key:
        params["api_key"] = api_key

    # Ollama-specific configuration
    if provider == "ollama":
        params["api_base"] = credentials.get("base_url", settings.OLLAMA_BASE_URL) if credentials else settings.OLLAMA_BASE_URL

    # Add usage tracking context via metadata (not forwarded to provider)
    if usage_context:
        params["metadata"] = {
            "usage_org_id": usage_context.get("org_id"),
            "usage_user_id": usage_context.get("user_id"),
            "usage_agent_id": usage_context.get("agent_id"),
            "usage_conversation_id": usage_context.get("conversation_id"),
            "usage_workflow_id": usage_context.get("workflow_id"),
            "usage_type": usage_context.get("usage_type", "chat"),
        }

    params.update(kwargs)

    logger.debug(f"LiteLLM streaming: model={model_string}")

    async for chunk in await litellm.acompletion(**params):
        if chunk.choices and chunk.choices[0].delta:
            delta = chunk.choices[0].delta
            if hasattr(delta, 'content') and delta.content:
                yield delta.content


async def execute_with_tools(
    provider: str,
    model: str,
    messages: List[Dict[str, Any]],
    tools: List[MCPTool],
    tool_executor: callable,
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    credentials: Optional[Dict[str, Any]] = None,
    max_iterations: int = 10,
    usage_context: Optional[Dict[str, Any]] = None
) -> AsyncIterator[ToolCallEvent]:
    """
    Execute completion with tool calling loop.

    This implements the tool calling loop:
    1. Call LLM with tools
    2. If LLM returns tool_calls, execute them
    3. Send tool results back to LLM
    4. Repeat until LLM returns final response

    Args:
        provider: Provider name
        model: Model name
        messages: Initial messages
        tools: List of MCP tools
        tool_executor: Async function to execute tools: async (name, args) -> result
        temperature: Sampling temperature
        max_tokens: Max tokens to generate
        credentials: Optional API credentials
        max_iterations: Maximum tool calling iterations
        usage_context: Optional dict with org_id, user_id, etc. for usage tracking

    Yields:
        ToolCallEvent objects for tool calls, results, and content
    """
    # Convert MCP tools to LiteLLM format
    litellm_tools = [mcp_tool_to_litellm_tool(t) for t in tools]

    # Copy messages to avoid mutating original
    current_messages = list(messages)

    for iteration in range(max_iterations):
        logger.debug(f"Tool execution iteration {iteration + 1}/{max_iterations}")

        # Call LLM with tools
        response = await chat_completion(
            provider=provider,
            model=model,
            messages=current_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=litellm_tools if litellm_tools else None,
            tool_choice="auto" if litellm_tools else None,
            credentials=credentials,
            usage_context=usage_context
        )

        choice = response.choices[0]
        assistant_message = choice.message

        # Check for tool calls
        if hasattr(assistant_message, 'tool_calls') and assistant_message.tool_calls:
            # Build assistant message for history
            tool_calls_data = []
            for tc in assistant_message.tool_calls:
                tool_calls_data.append({
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                })

            # Add assistant message with tool calls to history
            current_messages.append({
                "role": "assistant",
                "content": assistant_message.content or "",
                "tool_calls": tool_calls_data
            })

            # Execute each tool call
            for tool_call in assistant_message.tool_calls:
                func_name = tool_call.function.name
                try:
                    func_args = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    func_args = {}

                # Yield tool call event
                yield ToolCallEvent(
                    type="tool_call",
                    tool_name=func_name,
                    arguments=func_args,
                    tool_call_id=tool_call.id
                )

                # Execute tool
                try:
                    result = await tool_executor(func_name, func_args)
                    result_str = json.dumps(result) if isinstance(result, (dict, list)) else str(result)
                except Exception as e:
                    logger.error(f"Tool execution error: {func_name} - {e}")
                    result_str = json.dumps({"error": str(e)})

                # Yield tool result event
                yield ToolCallEvent(
                    type="tool_result",
                    tool_name=func_name,
                    result=result_str,
                    tool_call_id=tool_call.id
                )

                # Add tool result to messages
                current_messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result_str
                })
        else:
            # No tool calls - return final response
            if assistant_message.content:
                yield ToolCallEvent(
                    type="content",
                    content=assistant_message.content
                )
            return

    # Max iterations reached
    yield ToolCallEvent(
        type="content",
        content="I apologize, but I couldn't complete this task within the allowed iterations."
    )


# Router configuration and management

def configure_router(
    model_configs: List[Dict[str, Any]],
    fallbacks: Optional[List[Dict[str, List[str]]]] = None,
    routing_strategy: str = "simple-shuffle",
    num_retries: int = 3
) -> Router:
    """
    Configure the global LiteLLM router.

    Args:
        model_configs: List of model deployments in LiteLLM format
        fallbacks: Fallback mappings {model: [fallback_models]}
        routing_strategy: Load balancing strategy
        num_retries: Retry count on failure

    Returns:
        Configured Router instance
    """
    global _router

    _router = Router(
        model_list=model_configs,
        fallbacks=fallbacks or [],
        routing_strategy=routing_strategy,
        num_retries=num_retries,
        retry_after=2
    )

    logger.info(f"LiteLLM Router configured with {len(model_configs)} deployments")
    return _router


def get_router() -> Optional[Router]:
    """Get the configured router or None if not configured."""
    return _router


def get_default_router_config() -> Dict[str, Any]:
    """
    Get default router configuration based on environment settings.

    Returns:
        Router configuration dict
    """
    model_list = []

    # Add OpenAI if configured
    if settings.OPENAI_API_KEY:
        model_list.extend([
            {
                "model_name": "gpt-4",
                "litellm_params": {
                    "model": "gpt-4-turbo",
                    "api_key": settings.OPENAI_API_KEY,
                    "rpm": 100
                }
            },
            {
                "model_name": "gpt-3.5-turbo",
                "litellm_params": {
                    "model": "gpt-3.5-turbo",
                    "api_key": settings.OPENAI_API_KEY,
                    "rpm": 200
                }
            }
        ])

    # Add Anthropic if configured
    if settings.ANTHROPIC_API_KEY:
        model_list.extend([
            {
                "model_name": "claude-3",
                "litellm_params": {
                    "model": "claude-3-sonnet-20240229",
                    "api_key": settings.ANTHROPIC_API_KEY,
                    "rpm": 60
                }
            },
            {
                "model_name": "claude-3-opus",
                "litellm_params": {
                    "model": "claude-3-opus-20240229",
                    "api_key": settings.ANTHROPIC_API_KEY,
                    "rpm": 30
                }
            }
        ])

    # Add cross-provider fallbacks
    fallbacks = []
    if settings.OPENAI_API_KEY and settings.ANTHROPIC_API_KEY:
        # GPT-4 falls back to Claude
        model_list.append({
            "model_name": "gpt-4",
            "litellm_params": {
                "model": "claude-3-sonnet-20240229",
                "api_key": settings.ANTHROPIC_API_KEY
            }
        })
        # Claude falls back to GPT-4
        model_list.append({
            "model_name": "claude-3",
            "litellm_params": {
                "model": "gpt-4-turbo",
                "api_key": settings.OPENAI_API_KEY
            }
        })
        fallbacks = [
            {"gpt-4": ["claude-3"]},
            {"claude-3": ["gpt-4"]}
        ]

    return {
        "model_list": model_list,
        "fallbacks": fallbacks,
        "routing_strategy": "simple-shuffle",
        "num_retries": 3
    }


async def completion_with_router(
    model_name: str,
    messages: List[Dict[str, Any]],
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
    **kwargs
) -> Any:
    """
    Execute completion using the router with automatic fallbacks.

    Args:
        model_name: Logical model name (e.g., "gpt-4", "claude-3")
        messages: Chat messages
        temperature: Sampling temperature
        max_tokens: Max tokens
        tools: Optional tools

    Returns:
        Completion response

    Raises:
        ValueError: If router not configured
    """
    router = get_router()
    if not router:
        raise ValueError("Router not configured. Call configure_router() first.")

    params = {
        "model": model_name,
        "messages": messages,
        "temperature": temperature,
    }

    if max_tokens:
        params["max_tokens"] = max_tokens

    if tools:
        params["tools"] = tools
        params["tool_choice"] = "auto"

    params.update(kwargs)

    return await router.acompletion(**params)


# Utility functions

def list_supported_providers() -> List[str]:
    """List all providers supported by LiteLLM."""
    return list(litellm.provider_list)


def get_model_info(provider: str, model: str) -> Dict[str, Any]:
    """
    Get information about a model.

    Args:
        provider: Provider name
        model: Model name

    Returns:
        Model info including capabilities
    """
    model_string = get_model_string(provider, model)

    try:
        max_tokens = litellm.get_max_tokens(model=model_string)
    except Exception:
        max_tokens = None

    return {
        "provider": provider,
        "model": model,
        "model_string": model_string,
        "supports_tools": supports_tools(provider, model),
        "supports_parallel_tools": supports_parallel_tools(provider, model),
        "supports_streaming": True,  # Most providers support streaming
        "max_tokens": max_tokens
    }
