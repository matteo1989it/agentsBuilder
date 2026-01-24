"""
Agent execution event types.

Defines structured events for agent execution that can be:
- Streamed via WebSocket
- Logged for debugging
- Tracked for analytics
"""
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
from enum import Enum


class AgentEventType(str, Enum):
    """Types of events that can occur during agent execution."""
    # Content events
    CHUNK = "chunk"  # Text content chunk (alias for TOKEN)
    TOKEN = "token"  # Text token (alias for CHUNK)
    COMPLETE = "complete"  # Execution completed

    # Tool events
    TOOL_CALL_START = "tool_call_start"  # Tool execution started
    TOOL_CALL_END = "tool_call_end"  # Tool execution completed

    # Status events
    THINKING = "thinking"  # Agent is processing
    ERROR = "error"  # Error occurred

    # Workflow events
    WORKFLOW_START = "workflow_start"  # Workflow execution started
    WORKFLOW_COMPLETE = "workflow_complete"  # Workflow execution completed
    WORKFLOW_STEP_START = "workflow_step_start"  # Workflow step started
    WORKFLOW_STEP_COMPLETE = "workflow_step_complete"  # Workflow step completed


@dataclass
class AgentEvent:
    """
    Structured event from agent execution.

    Used to communicate agent activity to clients via WebSocket.
    """
    type: AgentEventType
    content: Optional[str] = None
    tool_name: Optional[str] = None
    tool_arguments: Optional[Dict[str, Any]] = None
    tool_result: Optional[Any] = None
    tool_call_id: Optional[str] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    data: Optional[Dict[str, Any]] = None  # Generic data field for workflow events

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = {"type": self.type.value if isinstance(self.type, AgentEventType) else self.type}

        if self.content is not None:
            result["content"] = self.content
        if self.tool_name is not None:
            result["tool_name"] = self.tool_name
        if self.tool_arguments is not None:
            result["tool_arguments"] = self.tool_arguments
        if self.tool_result is not None:
            # Truncate long tool results for WebSocket
            result_str = str(self.tool_result)
            if len(result_str) > 1000:
                result["tool_result"] = result_str[:1000] + "... (truncated)"
            else:
                result["tool_result"] = self.tool_result
        if self.tool_call_id is not None:
            result["tool_call_id"] = self.tool_call_id
        if self.error is not None:
            result["error"] = self.error
        if self.metadata is not None:
            result["metadata"] = self.metadata
        if self.data is not None:
            result["data"] = self.data

        return result

    @classmethod
    def chunk(cls, content: str) -> "AgentEvent":
        """Create a content chunk event."""
        return cls(type=AgentEventType.CHUNK, content=content)

    @classmethod
    def tool_call_start(
        cls,
        tool_name: str,
        arguments: Dict[str, Any],
        tool_call_id: Optional[str] = None
    ) -> "AgentEvent":
        """Create a tool call start event."""
        return cls(
            type=AgentEventType.TOOL_CALL_START,
            tool_name=tool_name,
            tool_arguments=arguments,
            tool_call_id=tool_call_id
        )

    @classmethod
    def tool_call_end(
        cls,
        tool_name: str,
        result: Any,
        tool_call_id: Optional[str] = None
    ) -> "AgentEvent":
        """Create a tool call end event."""
        return cls(
            type=AgentEventType.TOOL_CALL_END,
            tool_name=tool_name,
            tool_result=result,
            tool_call_id=tool_call_id
        )

    @classmethod
    def complete(cls, metadata: Optional[Dict[str, Any]] = None) -> "AgentEvent":
        """Create a completion event."""
        return cls(type=AgentEventType.COMPLETE, metadata=metadata)

    @classmethod
    def error(cls, message: str) -> "AgentEvent":
        """Create an error event."""
        return cls(type=AgentEventType.ERROR, error=message)

    @classmethod
    def thinking(cls, message: Optional[str] = None) -> "AgentEvent":
        """Create a thinking/processing event."""
        return cls(type=AgentEventType.THINKING, content=message)

    @classmethod
    def token(cls, token: str) -> "AgentEvent":
        """Create a token event (alias for chunk)."""
        return cls(type=AgentEventType.TOKEN, data={"token": token})

    # Workflow event factory methods
    @classmethod
    def workflow_start(cls, pattern: str, **kwargs) -> "AgentEvent":
        """Create a workflow start event."""
        return cls(
            type=AgentEventType.WORKFLOW_START,
            data={"pattern": pattern, **kwargs}
        )

    @classmethod
    def workflow_complete(cls, pattern: str, **kwargs) -> "AgentEvent":
        """Create a workflow complete event."""
        return cls(
            type=AgentEventType.WORKFLOW_COMPLETE,
            data={"pattern": pattern, **kwargs}
        )

    @classmethod
    def workflow_step_start(cls, step: int, **kwargs) -> "AgentEvent":
        """Create a workflow step start event."""
        return cls(
            type=AgentEventType.WORKFLOW_STEP_START,
            data={"step": step, **kwargs}
        )

    @classmethod
    def workflow_step_complete(cls, step: int, **kwargs) -> "AgentEvent":
        """Create a workflow step complete event."""
        return cls(
            type=AgentEventType.WORKFLOW_STEP_COMPLETE,
            data={"step": step, **kwargs}
        )
