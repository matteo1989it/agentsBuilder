"""
Node interfaces for the extensible node system.

Defines the contracts that all nodes must implement to work with the
workflow engine and factory pattern.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime


class NodeCategory(str, Enum):
    """Categories of nodes for organization and filtering."""
    TRIGGER = "trigger"
    ACTION = "action"
    CONTROL = "control"
    TRANSFORM = "transform"
    UTILITY = "utility"
    AI = "ai"
    INTEGRATION = "integration"


class NodeExecutionResult(BaseModel):
    """Result of node execution."""
    success: bool = Field(..., description="Whether execution succeeded")
    output: Optional[Any] = Field(None, description="Node output data")
    error: Optional[str] = Field(None, description="Error message if failed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Execution metadata")
    duration_ms: Optional[int] = Field(None, description="Execution duration in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class NodeConfiguration(BaseModel):
    """Configuration schema for a node."""
    type: str = Field(..., description="Node type identifier")
    name: str = Field(..., description="Human-readable node name")
    description: str = Field(..., description="Node description")
    category: NodeCategory = Field(..., description="Node category")
    icon: Optional[str] = Field(None, description="Icon identifier")
    color: Optional[str] = Field(None, description="Node color for UI")
    config_schema: Dict[str, Any] = Field(default_factory=dict, description="JSON schema for node configuration")
    input_ports: List[Dict[str, Any]] = Field(default_factory=list, description="Input port definitions")
    output_ports: List[Dict[str, Any]] = Field(default_factory=list, description="Output port definitions")
    tags: List[str] = Field(default_factory=list, description="Tags for search and filtering")


class NodeContext(BaseModel):
    """Execution context provided to nodes."""
    workflow_id: str = Field(..., description="Workflow ID")
    node_id: str = Field(..., description="Node ID")
    user_id: Optional[str] = Field(None, description="User ID executing the workflow")
    organization_id: str = Field(..., description="Organization ID")
    workspace_id: Optional[str] = Field(None, description="Workspace ID")
    variables: Dict[str, Any] = Field(default_factory=dict, description="Available variables")
    inputs: Dict[str, Any] = Field(default_factory=dict, description="Input data")
    settings: Dict[str, Any] = Field(default_factory=dict, description="Node-specific settings")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class INode(ABC):
    """
    Interface that all nodes must implement.
    
    Provides the contract for node execution, validation, and configuration.
    """
    
    @property
    @abstractmethod
    def config(self) -> NodeConfiguration:
        """Get node configuration."""
        pass
    
    @abstractmethod
    async def execute(self, context: NodeContext) -> NodeExecutionResult:
        """
        Execute the node.
        
        Args:
            context: Execution context with variables and inputs
            
        Returns:
            Execution result with output data
        """
        pass
    
    @abstractmethod
    async def validate(self, context: NodeContext) -> Tuple[bool, List[str]]:
        """
        Validate node configuration and inputs.
        
        Args:
            context: Execution context
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        pass
    
    @abstractmethod
    async def get_schema(self) -> Dict[str, Any]:
        """
        Get JSON schema for node configuration.
        
        Returns:
            JSON schema dictionary
        """
        pass


class ITriggerNode(INode):
    """
    Interface for trigger nodes that start workflows.
    
    Trigger nodes are special nodes that can initiate workflow execution
    based on external events or conditions.
    """
    
    @abstractmethod
    async def can_trigger(self, context: NodeContext) -> bool:
        """
        Check if this trigger can activate.
        
        Args:
            context: Execution context
            
        Returns:
            True if trigger should activate
        """
        pass
    
    @abstractmethod
    async def get_trigger_data(self, context: NodeContext) -> Dict[str, Any]:
        """
        Get data that triggered this node.
        
        Args:
            context: Execution context
            
        Returns:
            Trigger data dictionary
        """
        pass


class IActionNode(INode):
    """
    Interface for action nodes that perform tasks.
    
    Action nodes are the most common type of node that perform
    specific actions within a workflow.
    """
    
    @abstractmethod
    async def get_available_actions(self, context: NodeContext) -> List[Dict[str, Any]]:
        """
        Get list of available actions for this node.
        
        Args:
            context: Execution context
            
        Returns:
            List of available actions with metadata
        """
        pass


class IControlNode(INode):
    """
    Interface for control flow nodes.
    
    Control nodes manage workflow execution flow, branching,
    looping, and conditional logic.
    """
    
    @abstractmethod
    async def get_next_nodes(self, context: NodeContext) -> List[str]:
        """
        Get next node IDs to execute.
        
        Args:
            context: Execution context
            
        Returns:
            List of next node IDs
        """
        pass


class ITransformNode(INode):
    """
    Interface for data transformation nodes.
    
    Transform nodes modify, process, or convert data within
    the workflow.
    """
    
    @abstractmethod
    async def transform(self, data: Any, context: NodeContext) -> Any:
        """
        Transform input data.
        
        Args:
            data: Input data to transform
            context: Execution context
            
        Returns:
            Transformed data
        """
        pass


class IIntegrationNode(INode):
    """
    Interface for integration nodes.
    
    Integration nodes connect to external systems, APIs,
    and third-party services.
    """
    
    @abstractmethod
    async def test_connection(self, context: NodeContext) -> Tuple[bool, str]:
        """
        Test connection to external system.
        
        Args:
            context: Execution context
            
        Returns:
            Tuple of (success, message)
        """
        pass
    
    @abstractmethod
    async def get_endpoints(self, context: NodeContext) -> List[Dict[str, Any]]:
        """
        Get available endpoints for this integration.
        
        Args:
            context: Execution context
            
        Returns:
            List of available endpoints
        """
        pass
