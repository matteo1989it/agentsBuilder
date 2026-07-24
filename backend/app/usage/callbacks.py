"""
LiteLLM callback handler for automatic usage tracking.

Integrates with LiteLLM's callback system to automatically:
- Log all completion requests
- Track token usage and costs
- Record success/failure status
- Measure latency
"""

import logging
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime
import litellm
from litellm.integrations.custom_logger import CustomLogger

from app.usage.models import UsageRecordCreate, UsageType
from app.usage.service import UsageService

logger = logging.getLogger(__name__)

# Global callback instance
_usage_callback: Optional["UsageCallback"] = None


class UsageCallback(CustomLogger):
    """
    LiteLLM callback handler for usage tracking.

    This callback is automatically invoked by LiteLLM for every
    completion request, logging usage to MongoDB.

    Usage context is passed via litellm.completion() metadata parameter:
    - usage_org_id: Organization ID
    - usage_user_id: User ID
    - usage_agent_id: Agent ID
    - usage_conversation_id: Conversation ID
    - usage_workflow_id: Workflow ID
    - usage_type: Usage type (chat, agent, workflow)
    """

    def __init__(self, usage_service: UsageService):
        """
        Initialize callback with usage service.

        Args:
            usage_service: Service for recording usage
        """
        self.usage_service = usage_service
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def _get_loop(self) -> asyncio.AbstractEventLoop:
        """Get or create event loop for async operations."""
        try:
            return asyncio.get_running_loop()
        except RuntimeError:
            if self._loop is None or self._loop.is_closed():
                self._loop = asyncio.new_event_loop()
            return self._loop

    def _extract_context(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """Extract usage context from metadata."""
        # LiteLLM stores metadata in litellm_params or directly in kwargs
        metadata = kwargs.get("litellm_params", {}).get("metadata", {})
        if not metadata:
            metadata = kwargs.get("metadata", {})

        return {
            "org_id": metadata.get("usage_org_id"),
            "user_id": metadata.get("usage_user_id"),
            "agent_id": metadata.get("usage_agent_id"),
            "conversation_id": metadata.get("usage_conversation_id"),
            "workflow_id": metadata.get("usage_workflow_id"),
            "usage_type": metadata.get("usage_type", UsageType.CHAT),
        }

    def _extract_model_info(self, kwargs: Dict[str, Any]) -> Dict[str, str]:
        """Extract provider and model from kwargs."""
        model = kwargs.get("model", "unknown")

        # Determine provider from model string
        if "/" in model:
            provider = model.split("/")[0]
        elif model.startswith("gpt") or model.startswith("o1"):
            provider = "openai"
        elif model.startswith("claude"):
            provider = "anthropic"
        else:
            provider = "unknown"

        return {"provider": provider, "model": model}

    def log_success_event(self, kwargs, response_obj, start_time, end_time):
        """
        Sync callback for successful completion.

        Called by LiteLLM after a successful API call.
        """
        try:
            context = self._extract_context(kwargs)

            # Skip if no org_id (can't track without organization)
            if not context.get("org_id"):
                logger.debug("Skipping usage tracking: no org_id in context")
                return

            model_info = self._extract_model_info(kwargs)

            # Extract usage from response
            usage = getattr(response_obj, "usage", None)
            prompt_tokens = getattr(usage, "prompt_tokens", 0) if usage else 0
            completion_tokens = getattr(usage, "completion_tokens", 0) if usage else 0
            total_tokens = getattr(usage, "total_tokens", 0) if usage else prompt_tokens + completion_tokens

            # Calculate cost
            try:
                cost = litellm.completion_cost(completion_response=response_obj)
            except Exception:
                cost = 0.0

            # Calculate latency
            latency_ms = None
            if start_time and end_time:
                latency_ms = (end_time - start_time).total_seconds() * 1000

            record = UsageRecordCreate(
                org_id=context["org_id"],
                user_id=context.get("user_id"),
                agent_id=context.get("agent_id"),
                conversation_id=context.get("conversation_id"),
                workflow_id=context.get("workflow_id"),
                provider=model_info["provider"],
                model=model_info["model"],
                usage_type=context.get("usage_type", UsageType.CHAT),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cost_usd=cost or 0.0,
                latency_ms=latency_ms,
                success=True,
                metadata={
                    "response_id": getattr(response_obj, "id", None),
                    "finish_reason": getattr(response_obj.choices[0], "finish_reason", None) if response_obj.choices else None,
                }
            )

            # Schedule async recording
            loop = self._get_loop()
            if loop.is_running():
                asyncio.create_task(self._record_async(record))
            else:
                loop.run_until_complete(self._record_async(record))

        except Exception as e:
            logger.error(f"Error in usage callback (success): {e}")

    def log_failure_event(self, kwargs, response_obj, start_time, end_time):
        """
        Sync callback for failed completion.

        Called by LiteLLM after a failed API call.
        """
        try:
            context = self._extract_context(kwargs)

            if not context.get("org_id"):
                return

            model_info = self._extract_model_info(kwargs)

            # Calculate latency
            latency_ms = None
            if start_time and end_time:
                latency_ms = (end_time - start_time).total_seconds() * 1000

            # Extract error message
            error_msg = str(response_obj) if response_obj else "Unknown error"

            record = UsageRecordCreate(
                org_id=context["org_id"],
                user_id=context.get("user_id"),
                agent_id=context.get("agent_id"),
                conversation_id=context.get("conversation_id"),
                workflow_id=context.get("workflow_id"),
                provider=model_info["provider"],
                model=model_info["model"],
                usage_type=context.get("usage_type", UsageType.CHAT),
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                cost_usd=0.0,
                latency_ms=latency_ms,
                success=False,
                error=error_msg[:500],  # Truncate long errors
            )

            loop = self._get_loop()
            if loop.is_running():
                asyncio.create_task(self._record_async(record))
            else:
                loop.run_until_complete(self._record_async(record))

        except Exception as e:
            logger.error(f"Error in usage callback (failure): {e}")

    async def async_log_success_event(self, kwargs, response_obj, start_time, end_time):
        """
        Async callback for successful completion.

        Preferred when running in async context.
        """
        try:
            context = self._extract_context(kwargs)

            if not context.get("org_id"):
                logger.debug("Skipping usage tracking: no org_id in context")
                return

            model_info = self._extract_model_info(kwargs)

            usage = getattr(response_obj, "usage", None)
            prompt_tokens = getattr(usage, "prompt_tokens", 0) if usage else 0
            completion_tokens = getattr(usage, "completion_tokens", 0) if usage else 0
            total_tokens = getattr(usage, "total_tokens", 0) if usage else prompt_tokens + completion_tokens

            try:
                cost = litellm.completion_cost(completion_response=response_obj)
            except Exception:
                cost = 0.0

            latency_ms = None
            if start_time and end_time:
                latency_ms = (end_time - start_time).total_seconds() * 1000

            record = UsageRecordCreate(
                org_id=context["org_id"],
                user_id=context.get("user_id"),
                agent_id=context.get("agent_id"),
                conversation_id=context.get("conversation_id"),
                workflow_id=context.get("workflow_id"),
                provider=model_info["provider"],
                model=model_info["model"],
                usage_type=context.get("usage_type", UsageType.CHAT),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cost_usd=cost or 0.0,
                latency_ms=latency_ms,
                success=True,
                metadata={
                    "response_id": getattr(response_obj, "id", None),
                }
            )

            await self.usage_service.record_usage(record)

        except Exception as e:
            logger.error(f"Error in async usage callback (success): {e}")

    async def async_log_failure_event(self, kwargs, response_obj, start_time, end_time):
        """
        Async callback for failed completion.
        """
        try:
            context = self._extract_context(kwargs)

            if not context.get("org_id"):
                return

            model_info = self._extract_model_info(kwargs)

            latency_ms = None
            if start_time and end_time:
                latency_ms = (end_time - start_time).total_seconds() * 1000

            error_msg = str(response_obj) if response_obj else "Unknown error"

            record = UsageRecordCreate(
                org_id=context["org_id"],
                user_id=context.get("user_id"),
                agent_id=context.get("agent_id"),
                conversation_id=context.get("conversation_id"),
                workflow_id=context.get("workflow_id"),
                provider=model_info["provider"],
                model=model_info["model"],
                usage_type=context.get("usage_type", UsageType.CHAT),
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                cost_usd=0.0,
                latency_ms=latency_ms,
                success=False,
                error=error_msg[:500],
            )

            await self.usage_service.record_usage(record)

        except Exception as e:
            logger.error(f"Error in async usage callback (failure): {e}")

    async def _record_async(self, record: UsageRecordCreate):
        """Helper to record usage asynchronously."""
        try:
            await self.usage_service.record_usage(record)
        except Exception as e:
            logger.error(f"Failed to record usage: {e}")


def initialize_usage_callback(usage_service: UsageService) -> UsageCallback:
    """
    Initialize and register the usage callback with LiteLLM.

    Args:
        usage_service: Service for recording usage

    Returns:
        Configured callback instance
    """
    global _usage_callback

    _usage_callback = UsageCallback(usage_service)

    # Register with LiteLLM
    litellm.callbacks = litellm.callbacks or []
    if _usage_callback not in litellm.callbacks:
        litellm.callbacks.append(_usage_callback)

    logger.info("LiteLLM usage callback registered")
    return _usage_callback


def get_usage_callback() -> Optional[UsageCallback]:
    """Get the current usage callback instance."""
    return _usage_callback
