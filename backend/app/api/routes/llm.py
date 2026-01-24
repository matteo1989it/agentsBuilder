"""
LLM API routes for LiteLLM-based model interactions.

Provides endpoints for:
- Listing available providers and models
- Getting model capabilities
- Direct chat completions (for testing/admin)
"""
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, APIRouter, Depends
from pydantic import BaseModel, Field
import litellm

from app.agents.litellm_providers import (
    chat_completion,
    stream_chat_completion,
    get_model_string,
    supports_tools,
    supports_parallel_tools,
    list_supported_providers,
    get_model_info as get_litellm_model_info,
    get_router,
    configure_router,
    get_default_router_config
)
from app.config import settings

router = APIRouter(prefix="/api/llm", tags=["llm"])


# Request/Response Models

class CompletionRequest(BaseModel):
    """Request model for chat completion."""
    provider: str = Field(..., description="Model provider (openai, anthropic, ollama, etc.)")
    model: str = Field(..., description="Model name")
    messages: List[Dict[str, str]] = Field(..., description="Chat messages")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(default=None, description="Maximum tokens to generate")
    tools: Optional[List[Dict[str, Any]]] = Field(default=None, description="Optional tools")
    stream: bool = Field(default=False, description="Enable streaming")


class ModelInfo(BaseModel):
    """Model information response."""
    provider: str
    model: str
    model_string: str
    supports_tools: bool
    supports_parallel_tools: bool
    supports_streaming: bool
    max_tokens: Optional[int] = None


class ProviderInfo(BaseModel):
    """Provider information."""
    name: str
    configured: bool
    description: Optional[str] = None


# Endpoints

@router.get("/providers")
async def list_providers() -> Dict[str, Any]:
    """
    List all available LLM providers.

    Returns providers from LiteLLM along with their configuration status.
    """
    all_providers = list_supported_providers()

    # Check which providers are configured
    configured_providers = []
    if settings.OPENAI_API_KEY:
        configured_providers.append("openai")
    if settings.ANTHROPIC_API_KEY:
        configured_providers.append("anthropic")
    if settings.OLLAMA_BASE_URL:
        configured_providers.append("ollama")

    provider_info = []
    for p in all_providers:
        provider_info.append({
            "name": p,
            "configured": p in configured_providers
        })

    return {
        "providers": provider_info,
        "configured": configured_providers,
        "total": len(all_providers)
    }


@router.get("/models/{provider}")
async def list_provider_models(provider: str) -> Dict[str, Any]:
    """
    List available models for a specific provider.

    Args:
        provider: Provider name (openai, anthropic, ollama, etc.)
    """
    try:
        # Get all valid models from LiteLLM
        all_models = litellm.model_list

        # Filter by provider
        if provider == "openai":
            # OpenAI models don't have prefix
            provider_models = [m for m in all_models if not "/" in m and m.startswith(("gpt", "o1", "text", "davinci"))]
        elif provider == "anthropic":
            provider_models = [m for m in all_models if m.startswith("claude")]
        else:
            provider_models = [m for m in all_models if m.startswith(f"{provider}/")]
            # Remove prefix for cleaner display
            provider_models = [m.replace(f"{provider}/", "") for m in provider_models]

        # Common models for quick reference
        common_models = {
            "openai": ["gpt-4-turbo", "gpt-4", "gpt-3.5-turbo", "o1-preview", "o1-mini"],
            "anthropic": ["claude-3-5-sonnet-20241022", "claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"],
            "ollama": ["llama2", "llama3", "mistral", "mixtral", "codellama", "phi"],
            "groq": ["llama-3.1-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
        }

        return {
            "provider": provider,
            "models": provider_models[:50],  # Limit to first 50
            "common": common_models.get(provider, []),
            "total": len(provider_models)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/model/info")
async def get_model_info(
    provider: str,
    model: str
) -> ModelInfo:
    """
    Get detailed information about a specific model.

    Args:
        provider: Provider name
        model: Model name
    """
    try:
        info = get_litellm_model_info(provider, model)
        return ModelInfo(**info)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/completion")
async def create_completion(request: CompletionRequest) -> Dict[str, Any]:
    """
    Create a chat completion using LiteLLM.

    This endpoint provides direct access to LiteLLM for testing
    and administrative purposes. For agent-based interactions,
    use the WebSocket chat endpoint.
    """
    try:
        response = await chat_completion(
            provider=request.provider,
            model=request.model,
            messages=request.messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            tools=request.tools
        )

        return {
            "id": response.id,
            "model": response.model,
            "choices": [
                {
                    "index": idx,
                    "message": {
                        "role": choice.message.role,
                        "content": choice.message.content,
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": "function",
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments
                                }
                            }
                            for tc in (choice.message.tool_calls or [])
                        ] if choice.message.tool_calls else None
                    },
                    "finish_reason": choice.finish_reason
                }
                for idx, choice in enumerate(response.choices)
            ],
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            } if response.usage else None
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/router/status")
async def get_router_status() -> Dict[str, Any]:
    """
    Get LiteLLM router status.

    Returns information about the configured router including
    model deployments and fallback configuration.
    """
    router_instance = get_router()

    if not router_instance:
        return {
            "configured": False,
            "message": "Router not configured"
        }

    return {
        "configured": True,
        "model_list": len(router_instance.model_list) if router_instance.model_list else 0,
        "routing_strategy": settings.LITELLM_ROUTING_STRATEGY,
        "num_retries": settings.LITELLM_NUM_RETRIES
    }


@router.post("/router/configure")
async def configure_litellm_router() -> Dict[str, Any]:
    """
    Configure or reconfigure the LiteLLM router.

    Uses the default configuration based on available API keys.
    """
    try:
        config = get_default_router_config()
        router_instance = configure_router(
            model_configs=config["model_list"],
            fallbacks=config["fallbacks"],
            routing_strategy=config["routing_strategy"],
            num_retries=config["num_retries"]
        )

        return {
            "status": "configured",
            "model_count": len(config["model_list"]),
            "fallback_count": len(config["fallbacks"])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health() -> Dict[str, Any]:
    """
    Health check endpoint.

    Returns LiteLLM status and configured providers.
    """
    configured = []
    if settings.OPENAI_API_KEY:
        configured.append("openai")
    if settings.ANTHROPIC_API_KEY:
        configured.append("anthropic")
    if settings.OLLAMA_BASE_URL:
        configured.append("ollama")

    return {
        "status": "ok",
        "litellm_version": getattr(litellm, "version", "unknown"),
        "use_litellm": settings.USE_LITELLM,
        "configured_providers": configured,
        "router_configured": get_router() is not None
    }
