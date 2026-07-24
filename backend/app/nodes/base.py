"""
Base node implementation and common node types.

Provides the foundation for creating workflow nodes with the
factory pattern system.
"""
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
import time

from .interfaces import (
    INode, ITriggerNode, IActionNode, IControlNode, 
    ITransformNode, IIntegrationNode,
    NodeConfiguration, NodeCategory, NodeContext, NodeExecutionResult
)

logger = logging.getLogger(__name__)


class BaseNode(INode):
    """
    Base implementation of INode.
    
    Provides common functionality for all node types.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize base node.
        
        Args:
            config: Node configuration dictionary
        """
        self.config_data = config
        self._node_config = self._build_config()
    
    def _build_config(self) -> NodeConfiguration:
        """
        Build node configuration. Override in subclasses.
        
        Returns:
            Node configuration
        """
        return NodeConfiguration(
            type="base",
            name="Base Node",
            description="Base node implementation",
            category=NodeCategory.UTILITY,
            icon="node",
            color="gray"
        )
    
    @property
    def config(self) -> NodeConfiguration:
        """Get node configuration."""
        return self._node_config
    
    async def execute(self, context: NodeContext) -> NodeExecutionResult:
        """
        Execute the node. Override in subclasses.
        
        Args:
            context: Execution context
            
        Returns:
            Execution result
        """
        start_time = time.time()
        
        try:
            # Validate inputs
            is_valid, errors = await self.validate(context)
            if not is_valid:
                return NodeExecutionResult(
                    success=False,
                    error=f"Validation failed: {'; '.join(errors)}",
                    duration_ms=int((time.time() - start_time) * 1000)
                )
            
            # Perform execution (override in subclasses)
            output = await self._execute_internal(context)
            
            return NodeExecutionResult(
                success=True,
                output=output,
                duration_ms=int((time.time() - start_time) * 1000)
            )
            
        except Exception as e:
            logger.error(f"Node execution failed: {e}", exc_info=True)
            return NodeExecutionResult(
                success=False,
                error=str(e),
                duration_ms=int((time.time() - start_time) * 1000)
            )
    
    async def _execute_internal(self, context: NodeContext) -> Any:
        """
        Internal execution method. Override in subclasses.
        
        Args:
            context: Execution context
            
        Returns:
            Node output
        """
        return "Base node executed"
    
    async def validate(self, context: NodeContext) -> Tuple[bool, List[str]]:
        """
        Validate node configuration and inputs.
        
        Args:
            context: Execution context
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        # Basic validation
        if not context.node_id:
            errors.append("Node ID is required")
        
        if not context.workflow_id:
            errors.append("Workflow ID is required")
        
        return len(errors) == 0, errors
    
    async def get_schema(self) -> Dict[str, Any]:
        """
        Get JSON schema for node configuration.
        
        Returns:
            JSON schema dictionary
        """
        return {
            "type": "object",
            "properties": {
                "type": {"type": "string", "const": self.config.type},
                "name": {"type": "string"},
                "description": {"type": "string"}
            },
            "required": ["type"]
        }


class TriggerNode(BaseNode, ITriggerNode):
    """
    Base trigger node implementation.
    
    Trigger nodes start workflows based on external events.
    """
    
    def _build_config(self) -> NodeConfiguration:
        """Build trigger node configuration."""
        return NodeConfiguration(
            type="trigger",
            name="Trigger",
            description="Starts workflow execution",
            category=NodeCategory.TRIGGER,
            icon="bolt",
            color="yellow",
            input_ports=[],
            output_ports=[
                {"name": "trigger_data", "type": "object", "description": "Data that triggered the workflow"}
            ]
        )
    
    async def can_trigger(self, context: NodeContext) -> bool:
        """
        Check if this trigger can activate.
        
        Args:
            context: Execution context
            
        Returns:
            True if trigger should activate
        """
        # Override in subclasses
        return True
    
    async def get_trigger_data(self, context: NodeContext) -> Dict[str, Any]:
        """
        Get data that triggered this node.
        
        Args:
            context: Execution context
            
        Returns:
            Trigger data dictionary
        """
        # Override in subclasses
        return {"triggered_at": datetime.utcnow().isoformat()}
    
    async def _execute_internal(self, context: NodeContext) -> Any:
        """Execute trigger node."""
        if not await self.can_trigger(context):
            raise ValueError("Trigger conditions not met")
        
        return await self.get_trigger_data(context)


class ActionNode(BaseNode, IActionNode):
    """
    Base action node implementation.
    
    Action nodes perform specific tasks within workflows.
    """
    
    def _build_config(self) -> NodeConfiguration:
        """Build action node configuration."""
        return NodeConfiguration(
            type="action",
            name="Action",
            description="Performs a specific action",
            category=NodeCategory.ACTION,
            icon="play",
            color="blue",
            input_ports=[
                {"name": "input", "type": "any", "description": "Input data"}
            ],
            output_ports=[
                {"name": "output", "type": "any", "description": "Action result"}
            ]
        )
    
    async def get_available_actions(self, context: NodeContext) -> List[Dict[str, Any]]:
        """
        Get list of available actions for this node.
        
        Args:
            context: Execution context
            
        Returns:
            List of available actions with metadata
        """
        # Override in subclasses
        return [
            {
                "name": "default_action",
                "description": "Default action",
                "parameters": {}
            }
        ]


class ControlNode(BaseNode, IControlNode):
    """
    Base control node implementation.
    
    Control nodes manage workflow execution flow.
    """
    
    def _build_config(self) -> NodeConfiguration:
        """Build control node configuration."""
        return NodeConfiguration(
            type="control",
            name="Control",
            description="Controls workflow execution flow",
            category=NodeCategory.CONTROL,
            icon="git-branch",
            color="purple",
            input_ports=[
                {"name": "input", "type": "any", "description": "Input data"}
            ],
            output_ports=[
                {"name": "true", "type": "any", "description": "True branch output"},
                {"name": "false", "type": "any", "description": "False branch output"}
            ]
        )
    
    async def get_next_nodes(self, context: NodeContext) -> List[str]:
        """
        Get next node IDs to execute.
        
        Args:
            context: Execution context
            
        Returns:
            List of next node IDs
        """
        # Override in subclasses
        return []


class TransformNode(BaseNode, ITransformNode):
    """
    Base transform node implementation.
    
    Transform nodes modify and process data.
    """
    
    def _build_config(self) -> NodeConfiguration:
        """Build transform node configuration."""
        return NodeConfiguration(
            type="transform",
            name="Transform",
            description="Transforms input data",
            category=NodeCategory.TRANSFORM,
            icon="refresh-cw",
            color="green",
            input_ports=[
                {"name": "input", "type": "any", "description": "Data to transform"}
            ],
            output_ports=[
                {"name": "output", "type": "any", "description": "Transformed data"}
            ]
        )
    
    async def transform(self, data: Any, context: NodeContext) -> Any:
        """
        Transform input data.
        
        Args:
            data: Input data to transform
            context: Execution context
            
        Returns:
            Transformed data
        """
        # Override in subclasses
        return data
    
    async def _execute_internal(self, context: NodeContext) -> Any:
        """Execute transform node."""
        input_data = context.inputs.get("input")
        return await self.transform(input_data, context)


class IntegrationNode(BaseNode, IIntegrationNode):
    """
    Base integration node implementation.
    
    Integration nodes connect to external systems.
    """
    
    def _build_config(self) -> NodeConfiguration:
        """Build integration node configuration."""
        return NodeConfiguration(
            type="integration",
            name="Integration",
            description="Integrates with external systems",
            category=NodeCategory.INTEGRATION,
            icon="link",
            color="orange",
            input_ports=[
                {"name": "request", "type": "object", "description": "Request data"}
            ],
            output_ports=[
                {"name": "response", "type": "object", "description": "Response data"}
            ]
        )
    
    async def test_connection(self, context: NodeContext) -> Tuple[bool, str]:
        """
        Test connection to external system.
        
        Args:
            context: Execution context
            
        Returns:
            Tuple of (success, message)
        """
        # Override in subclasses
        return True, "Connection test successful"
    
    async def get_endpoints(self, context: NodeContext) -> List[Dict[str, Any]]:
        """
        Get available endpoints for this integration.
        
        Args:
            context: Execution context
            
        Returns:
            List of available endpoints
        """
        # Override in subclasses
        return []


class AINode(BaseNode):
    """
    Base AI node implementation.
    
    AI nodes interact with language models and AI services.
    """
    
    def _build_config(self) -> NodeConfiguration:
        """Build AI node configuration."""
        return NodeConfiguration(
            type="ai",
            name="AI",
            description="AI-powered node",
            category=NodeCategory.AI,
            icon="brain",
            color="pink",
            input_ports=[
                {"name": "prompt", "type": "string", "description": "Input prompt"},
                {"name": "context", "type": "object", "description": "Additional context"}
            ],
            output_ports=[
                {"name": "response", "type": "string", "description": "AI response"},
                {"name": "metadata", "type": "object", "description": "Response metadata"}
            ]
        )
    
    async def _execute_internal(self, context: NodeContext) -> Any:
        """Execute AI node."""
        # Override in subclasses
        return "AI response"


# Example specific node implementations

class StartTriggerNode(TriggerNode):
    """Manual start trigger node."""
    
    def _build_config(self) -> NodeConfiguration:
        return NodeConfiguration(
            type="start_trigger",
            name="Start",
            description="Manually starts workflow execution",
            category=NodeCategory.TRIGGER,
            icon="play",
            color="green",
            tags=["manual", "start", "trigger"]
        )
    
    async def can_trigger(self, context: NodeContext) -> bool:
        return True  # Always can be triggered manually


class WebhookTriggerNode(TriggerNode):
    """Webhook trigger node."""
    
    def _build_config(self) -> NodeConfiguration:
        return NodeConfiguration(
            type="webhook_trigger",
            name="Webhook",
            description="Triggers workflow via webhook",
            category=NodeCategory.TRIGGER,
            icon="webhook",
            color="blue",
            config_schema={
                "type": "object",
                "properties": {
                    "webhook_url": {"type": "string", "description": "Webhook URL"},
                    "method": {"type": "string", "enum": ["GET", "POST"], "default": "POST"},
                    "headers": {"type": "object", "description": "Request headers"}
                }
            },
            tags=["webhook", "api", "trigger"]
        )
    
    async def can_trigger(self, context: NodeContext) -> bool:
        # Check if webhook was called
        return context.inputs.get("webhook_called", False)


class AgentActionNode(ActionNode):
    """Agent action node."""
    
    def _build_config(self) -> NodeConfiguration:
        return NodeConfiguration(
            type="agent_action",
            name="Agent",
            description="Executes an AI agent",
            category=NodeCategory.AI,
            icon="bot",
            color="purple",
            config_schema={
                "type": "object",
                "properties": {
                    "agent_id": {"type": "string", "description": "Agent ID"},
                    "message": {"type": "string", "description": "Message to agent"}
                }
            },
            tags=["agent", "ai", "llm"]
        )
    
    async def _execute_internal(self, context: NodeContext) -> Any:
        agent_id = self.config_data.get("agent_id")
        message = self.config_data.get("message", context.inputs.get("message"))
        
        if not agent_id:
            raise ValueError("Agent ID is required")
        
        # Execute agent (implementation would go here)
        return f"Agent {agent_id} response to: {message}"


class ScriptExecutionNode(ActionNode):
    """Script execution node for bash, node, python."""
    
    def _build_config(self) -> NodeConfiguration:
        return NodeConfiguration(
            type="script_execution",
            name="Script",
            description="Executes local scripts",
            category=NodeCategory.ACTION,
            icon="terminal",
            color="red",
            config_schema={
                "type": "object",
                "properties": {
                    "script_type": {"type": "string", "enum": ["bash", "node", "python"], "description": "Script type"},
                    "script_content": {"type": "string", "description": "Script content"},
                    "timeout": {"type": "number", "default": 30, "description": "Timeout in seconds"}
                }
            },
            tags=["script", "bash", "node", "python", "execution"]
        )
    
    async def _execute_internal(self, context: NodeContext) -> Any:
        from app.services.script_executor import ScriptExecutionService, ScriptExecutionError

        script_type = self.config_data.get("script_type", "bash")
        script_content = self.config_data.get("script_content", "")
        timeout = int(self.config_data.get("timeout", 30))
        working_directory = self.config_data.get("working_directory")
        environment_vars = self.config_data.get("environment_vars", {})

        executor = ScriptExecutionService()

        try:
            result = await executor.execute_script(
                script_type=script_type,
                script_content=script_content,
                timeout=timeout,
                working_directory=working_directory,
                env_vars=environment_vars,
            )
        except ScriptExecutionError as exc:
            raise ValueError(str(exc))

        output = {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.exit_code,
            "duration_ms": result.duration_ms,
            "truncated": result.truncated,
        }

        return output
