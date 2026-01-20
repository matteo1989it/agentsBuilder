"""
Model provider implementations.

Supports multiple LLM providers:
- OpenAI (GPT-4, GPT-4-turbo)
- Anthropic (Claude 3.5 Sonnet, Claude 3 Opus)
- Ollama (local models)

All providers support streaming for real-time token generation.
"""
import logging
import asyncio
from typing import AsyncIterator, Dict, Any, Optional
import openai
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_community.chat_models import ChatOllama
from langchain_core.language_models.chat_models import BaseChatModel

from app.config import settings

logger = logging.getLogger(__name__)


def get_model_provider(
    provider: str,
    model: str,
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    streaming: bool = True,
    credentials: Optional[Dict[str, Any]] = None
) -> BaseChatModel:
    """
    Get LLM model provider instance.

    Args:
        provider: Provider name ("openai", "anthropic", "ollama")
        model: Model name (e.g., "gpt-4", "claude-3-opus", "llama2")
        temperature: Sampling temperature (0.0 to 2.0)
        max_tokens: Maximum tokens to generate
        streaming: Enable streaming mode
        credentials: Optional org-specific credentials to override defaults

    Returns:
        LangChain chat model instance

    Raises:
        ValueError: If provider is not supported

    Examples:
        >>> model = get_model_provider("openai", "gpt-4-turbo-preview", temperature=0.7)
        >>> model = get_model_provider("anthropic", "claude-3-sonnet-20240229")
        >>> model = get_model_provider("ollama", "llama2")
    """
    logger.info(f"Initializing {provider} provider with model: {model}")

    if provider == "openai":
        return _get_openai_model(model, temperature, max_tokens, streaming, credentials)
    elif provider == "anthropic":
        return _get_anthropic_model(model, temperature, max_tokens, streaming, credentials)
    elif provider == "ollama":
        return _get_ollama_model(model, temperature, max_tokens, streaming, credentials)
    else:
        raise ValueError(
            f"Unsupported provider: {provider}. "
            f"Supported: openai, anthropic, ollama"
        )


def _get_openai_model(
    model: str,
    temperature: float,
    max_tokens: Optional[int],
    streaming: bool,
    credentials: Optional[Dict[str, Any]] = None
) -> ChatOpenAI:
    """
    Get OpenAI model instance.

    Args:
        model: Model name (e.g., "gpt-4", "gpt-4-turbo-preview", "gpt-3.5-turbo")
        temperature: Sampling temperature
        max_tokens: Maximum tokens to generate
        streaming: Enable streaming
        credentials: Optional org-specific credentials

    Returns:
        ChatOpenAI instance
    """
    # Use org credentials if provided, otherwise fall back to environment
    api_key = (credentials or {}).get("api_key") or settings.OPENAI_API_KEY

    kwargs = {
        "model": model,
        "temperature": temperature,
        "streaming": streaming,
        "api_key": api_key,
    }

    if max_tokens:
        kwargs["max_tokens"] = max_tokens

    return ChatOpenAI(**kwargs)


def _get_anthropic_model(
    model: str,
    temperature: float,
    max_tokens: Optional[int],
    streaming: bool,
    credentials: Optional[Dict[str, Any]] = None
) -> ChatAnthropic:
    """
    Get Anthropic model instance.

    Args:
        model: Model name (e.g., "claude-3-opus-20240229", "claude-3-sonnet-20240229")
        temperature: Sampling temperature
        max_tokens: Maximum tokens to generate
        streaming: Enable streaming
        credentials: Optional org-specific credentials

    Returns:
        ChatAnthropic instance
    """
    # Use org credentials if provided, otherwise fall back to environment
    api_key = (credentials or {}).get("api_key") or settings.ANTHROPIC_API_KEY

    kwargs = {
        "model": model,
        "temperature": temperature,
        "streaming": streaming,
        "anthropic_api_key": api_key,
    }

    if max_tokens:
        kwargs["max_tokens"] = max_tokens
    else:
        # Anthropic requires max_tokens
        kwargs["max_tokens"] = 4096

    return ChatAnthropic(**kwargs)


def _get_ollama_model(
    model: str,
    temperature: float,
    max_tokens: Optional[int],
    streaming: bool,
    credentials: Optional[Dict[str, Any]] = None
) -> ChatOllama:
    """
    Get Ollama model instance.

    Args:
        model: Model name (e.g., "llama2", "mistral", "codellama")
        temperature: Sampling temperature
        max_tokens: Maximum tokens to generate
        streaming: Enable streaming
        credentials: Optional org-specific credentials

    Returns:
        ChatOllama instance
    """
    # Use org credentials if provided, otherwise fall back to environment
    base_url = (credentials or {}).get("base_url") or settings.OLLAMA_BASE_URL

    kwargs = {
        "model": model,
        "temperature": temperature,
        "base_url": base_url,
    }

    if max_tokens:
        kwargs["num_predict"] = max_tokens

    return ChatOllama(**kwargs)


async def stream_chat_response(
    model: BaseChatModel,
    messages: list[Dict[str, str]],
    retries: int = 1,
    retry_delay: float = 1.5,
) -> AsyncIterator[str]:
    """
    Stream chat response from model.

    Args:
        model: LangChain chat model
        messages: List of chat messages with 'role' and 'content'

    Yields:
        Token strings as they're generated

    Example:
        >>> model = get_model_provider("openai", "gpt-4")
        >>> messages = [{"role": "user", "content": "Hello!"}]
        >>> async for token in stream_chat_response(model, messages):
        ...     print(token, end="", flush=True)
    """
    # Convert messages to LangChain format
    from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

    lc_messages = []
    for msg in messages:
        role = msg["role"]
        content = msg["content"]

        if role == "system":
            lc_messages.append(SystemMessage(content=content))
        elif role == "user":
            lc_messages.append(HumanMessage(content=content))
        elif role == "assistant":
            lc_messages.append(AIMessage(content=content))
        else:
            logger.warning(f"Unknown message role: {role}")

    # Stream response with simple retry on transient OpenAI errors.
    for attempt in range(retries + 1):
        has_streamed = False
        try:
            async for chunk in model.astream(lc_messages):
                has_streamed = True
                if hasattr(chunk, "content"):
                    yield chunk.content
                else:
                    yield str(chunk)
            return
        except openai.APIError as e:
            # Only retry before any tokens were streamed to avoid duplicates.
            retryable = (e.status_code is None or 500 <= e.status_code < 600) and not has_streamed
            if attempt < retries and retryable:
                logger.warning(f"Retrying stream due to APIError (attempt {attempt + 1}): {e}")
                await asyncio.sleep(retry_delay * (attempt + 1))
                continue
            logger.error(f"Error streaming response: {e}")
            raise
        except Exception as e:
            logger.error(f"Error streaming response: {e}")
            raise


async def get_chat_response(
    model: BaseChatModel,
    messages: list[Dict[str, str]],
    retries: int = 1,
    retry_delay: float = 1.5,
) -> str:
    """
    Get complete chat response from model (non-streaming).

    Args:
        model: LangChain chat model
        messages: List of chat messages

    Returns:
        Complete response string

    Example:
        >>> model = get_model_provider("openai", "gpt-4")
        >>> messages = [{"role": "user", "content": "Hello!"}]
        >>> response = await get_chat_response(model, messages)
    """
    # Convert messages
    from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

    lc_messages = []
    for msg in messages:
        role = msg["role"]
        content = msg["content"]

        if role == "system":
            lc_messages.append(SystemMessage(content=content))
        elif role == "user":
            lc_messages.append(HumanMessage(content=content))
        elif role == "assistant":
            lc_messages.append(AIMessage(content=content))

    # Get response with simple retry on transient OpenAI errors
    for attempt in range(retries + 1):
        try:
            response = await model.ainvoke(lc_messages)
            return response.content
        except openai.APIError as e:
            retryable = e.status_code is None or 500 <= e.status_code < 600
            if attempt < retries and retryable:
                logger.warning(f"Retrying completion due to APIError (attempt {attempt + 1}): {e}")
                await asyncio.sleep(retry_delay * (attempt + 1))
                continue
            logger.error(f"Error getting response: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting response: {e}")
            raise
