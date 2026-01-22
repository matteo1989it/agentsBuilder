"""
Workflow Orchestrator Agent

AI-powered agent that can create, update, and manipulate workflows
through natural language, templates, and visual manipulation.
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.nodes.base import BaseNode
from app.nodes.interfaces import NodeConfiguration, NodeContext, NodeExecutionResult
from app.nodes.factory import get_node_registry
from app.crud.workflow_template import workflow_template_crud

logger = logging.getLogger(__name__)


class WorkflowGenerationMode(str, Enum):
    """Modes for workflow generation."""
    NATURAL_LANGUAGE = "natural_language"
    TEMPLATE_BASED = "template_based"
    VISUAL_MANIPULATION = "visual_manipulation"
    HYBRID = "hybrid"


class WorkflowTemplate(BaseModel):
    """Workflow template for the orchestrator."""
    id: str
    name: str
    description: str
    category: str
    template_data: Dict[str, Any]
    created_by: str
    created_at: datetime
    is_system: bool = False


class WorkflowGenerationRequest(BaseModel):
    """Request for workflow generation."""
    mode: WorkflowGenerationMode = Field(..., description="Generation mode")
    description: str = Field(..., description="Natural language description of desired workflow")
    input_data: Optional[Dict[str, Any]] = Field(None, description="Initial data or context")
    template_id: Optional[str] = Field(None, description="Template ID to use")
    organization_id: str = Field(..., description="Organization ID")
    workspace_id: Optional[str] = Field(None, description="Workspace ID (for context)")
    agent_config: Optional[Dict[str, Any]] = Field(None, description="AI agent configuration")


class WorkflowManipulationAction(BaseModel):
    """Action for visual workflow manipulation."""
    type: str = Field(..., description="Action type")
    node_id: Optional[str] = Field(None, description="Target node ID")
    parameters: Optional[Dict[str, Any]] = Field(None, description="Action parameters")
    position: Optional[Dict[str, float]] = Field(None, description="Node position")


class WorkflowUpdate(BaseModel):
    """Workflow update request."""
    workflow_id: str = Field(..., description="Workflow ID")
    nodes: List[Dict[str, Any]] = Field(..., description="Updated node definitions")
    edges: List[Dict[str, Any]] = Field(..., description="Updated edge definitions")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Workflow metadata")


class WorkflowOrchestratorAgent(BaseNode):
    """
    AI-powered workflow orchestrator agent.
    
    Capabilities:
    - Generate workflows from natural language descriptions
    - Create workflows from templates
    - Manipulate existing workflows visually
    - Optimize workflow performance and structure
    - Suggest improvements and best practices
    """
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the orchestrator agent."""
        super().__init__(config)
        self.workflow_engine = WorkflowEngine()
        self.node_registry = get_node_registry()
        self.generation_history: List[Dict[str, Any]] = []
        
        # AI configuration
        self.ai_model = config.get("model", "gpt-4")
        self.temperature = config.get("temperature", 0.7)
        self.max_tokens = config.get("max_tokens", 4000)
    
    async def execute(self, context: NodeContext) -> NodeExecutionResult:
        """
        Execute the orchestrator agent.
        
        Args:
            context: Execution context
            
        Returns:
            Execution result
        """
        start_time = datetime.utcnow()
        
        try:
            # Get generation mode from input
            mode = WorkflowGenerationMode(
                context.inputs.get("mode", WorkflowGenerationMode.NATURAL_LANGUAGE)
            )
            
            # Execute based on mode
            if mode == WorkflowGenerationMode.NATURAL_LANGUAGE:
                return await self._generate_from_natural_language(context)
            elif mode == WorkflowGenerationMode.TEMPLATE_BASED:
                return await self._generate_from_template(context)
            elif mode == WorkflowGenerationMode.VISUAL_MANIPULATION:
                return await self._manipulate_workflow(context)
            elif mode == WorkflowGenerationMode.HYBRID:
                return await self._generate_hybrid(context)
            else:
                raise ValueError(f"Unsupported generation mode: {mode}")
                
        except Exception as e:
            logger.error(f"Orchestrator execution failed: {e}")
            return NodeExecutionResult(
                success=False,
                error=str(e),
                duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000)
            )
    
    async def _generate_from_natural_language(self, context: NodeContext) -> NodeExecutionResult:
        """
        Generate workflow from natural language description.
        
        Args:
            context: Execution context
            
        Returns:
            Generated workflow data
        """
        description = context.inputs.get("description", "")
        input_data = context.inputs.get("input_data", {})
        organization_id = context.inputs.get("organization_id", context.organization_id)
        
        # Create AI prompt for workflow generation
        prompt = f"""
        You are an expert workflow automation architect. Create a workflow that accomplishes the following goal:

        Description: {description}

        Requirements:
        - Use the available node types from the system
        - Create efficient and logical flow
        - Include proper error handling and branching
        - Optimize for performance where possible
        - Follow best practices for workflow design

        Available Node Types:
        {', '.join([f"- {node_type}: {self._get_node_description(node_type)}" 
                        for node_type in self.node_registry.get_registered_types()])}

        Constraints:
        - Start with a trigger node
        - End with an appropriate terminal/action node
        - Include data validation and transformation as needed
        - Use conditional branching for decision logic
        - Parallel execution where beneficial
        - Include proper error handling and retry logic

        Please provide:
        1. A list of nodes with their configurations
        2. Edges connecting the nodes
        3. Node descriptions
        4. Workflow metadata

        Output format: JSON with the following structure:
        {{
            "name": "Workflow Name",
            "description": "Workflow description",
            "nodes": [...],
            "edges": [...],
            "metadata": {{
                "created_by": "orchestrator",
                "generation_mode": "natural_language",
                "ai_model": "{self.ai_model}"
            }}
        }}
        """
        
        # For now, return a mock workflow structure
        # In a real implementation, this would use the AI model
        mock_workflow = {
            "name": f"Generated: {description[:50]}...",
            "description": description,
            "nodes": [
                {
                    "id": "start_trigger_1",
                    "type": "start_trigger",
                    "data": {"label": "Start"},
                    "position": {"x": 100, "y": 100}
                },
                {
                    "id": "agent_action_1",
                    "type": "agent_action",
                    "data": {
                        "agent_id": "default_agent",
                        "message": "Process input data"
                    },
                    "position": {"x": 300, "y": 100}
                },
                {
                    "id": "script_execution_1",
                    "type": "script_execution",
                    "data": {
                        "script_type": "python",
                        "script_content": "print('Processing complete')"
                    },
                    "position": {"x": 500, "y": 100}
                }
            ],
            "edges": [
                {
                    "id": "edge_1",
                    "source": "start_trigger_1",
                    "target": "agent_action_1",
                    "sourceHandle": "output",
                    "targetHandle": "message"
                },
                {
                    "id": "edge_2",
                    "source": "agent_action_1",
                    "target": "script_execution_1",
                    "sourceHandle": "response",
                    "targetHandle": "input_data"
                }
            ],
            "metadata": {
                "created_by": "orchestrator",
                "generation_mode": "natural_language",
                "ai_model": self.ai_model,
                "organization_id": organization_id,
                "generated_at": datetime.utcnow().isoformat()
            }
        }
        
        # Save to generation history
        self.generation_history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "mode": "natural_language",
            "description": description,
            "result": mock_workflow
        })
        
        return NodeExecutionResult(
            success=True,
            output=mock_workflow
        )
    
    async def _generate_from_template(self, context: NodeContext) -> NodeExecutionResult:
        """
        Generate workflow from a template.
        
        Args:
            context: Execution context
            
        Returns:
            Generated workflow data
        """
        template_id = context.inputs.get("template_id")
        if not template_id:
            return NodeExecutionResult(
                success=False,
                error="Template ID is required"
            )
        
        # Get database from context settings
        from motor.motor_asyncio import AsyncIOMotorDatabase
        db = context.settings.get("db")
        if not db or not isinstance(db, AsyncIOMotorDatabase):
            return NodeExecutionResult(
                success=False,
                error="Database not available"
            )
        
        # Fetch template from database
        try:
            template = await workflow_template_crud.get(db, str(template_id))
            
            if not template:
                return NodeExecutionResult(
                    success=False,
                    error=f"Template {template_id} not found"
                )
            
            # Build workflow from template data
            template_data = template.template_data
            
            # Create nodes from template
            nodes = []
            edges = []
            
            # Add trigger nodes
            if "triggers" in template_data:
                for i, trigger_type in enumerate(template_data.get("triggers", [])):
                    nodes.append({
                        "id": f"trigger_{i}",
                        "type": trigger_type,
                        "data": {"label": f"{trigger_type}"},
                        "position": {"x": 100, "y": 100 + (i * 150)}
                    })
            
            # Add agent nodes
            if "agents" in template_data:
                for i, agent_type in enumerate(template_data.get("agents", [])):
                    nodes.append({
                        "id": f"agent_{i}",
                        "type": agent_type,
                        "data": {"label": f"{agent_type}"},
                        "position": {"x": 300, "y": 100 + (i * 150)}
                    })
            
            # Add automation nodes
            if "automation" in template_data:
                for i, automation_type in enumerate(template_data.get("automation", [])):
                    nodes.append({
                        "id": f"automation_{i}",
                        "type": automation_type,
                        "data": {"label": f"{automation_type}"},
                        "position": {"x": 500, "y": 100 + (i * 150)}
                    })
            
            # Create connections
            if len(nodes) > 1:
                for i in range(len(nodes) - 1):
                    edges.append({
                        "id": f"edge_{i}",
                        "source": nodes[i]["id"],
                        "target": nodes[i + 1]["id"],
                        "sourceHandle": "output",
                        "targetHandle": "input"
                    })
            
            template_workflow = {
                "name": template.name,
                "description": template.description or f"Created from template {template.name}",
                "nodes": nodes,
                "edges": edges,
                "metadata": {
                    "created_by": template.created_by,
                    "generation_mode": "template_based",
                    "template_id": template.id,
                    "generated_at": datetime.utcnow().isoformat()
                }
            }
            
            return NodeExecutionResult(
                success=True,
                output=template_workflow
            )
            
        except Exception as e:
            logger.error(f"Failed to load template: {e}")
            return NodeExecutionResult(
                success=False,
                error=f"Failed to load template: {str(e)}"
            )
    
    async def _manipulate_workflow(self, context: NodeContext) -> NodeExecutionResult:
        """
        Manipulate an existing workflow based on actions.
        
        Args:
            context: Execution context
            
        Returns:
            Workflow manipulation result
        """
        action = WorkflowManipulationAction(**context.inputs)
        
        # For now, return a mock manipulation result
        # In a real implementation, this would parse and modify the workflow
        mock_result = {
            "action": action.type,
            "success": True,
            "message": f"Performed {action.type} on workflow",
            "modified_at": datetime.utcnow().isoformat()
        }
        
        return NodeExecutionResult(
            success=True,
            output=mock_result
        )
    
    async def _generate_hybrid(self, context: NodeContext) -> NodeExecutionResult:
        """
        Generate workflow using hybrid approach (AI + templates).
        
        Args:
            context: Execution context
            
        Returns:
            Generated workflow data
        """
        description = context.inputs.get("description", "")
        template_id = context.inputs.get("template_id")
        
        # Use template as base and enhance with AI
        base_workflow = await self._generate_from_template(context)
        
        if base_workflow.success and isinstance(base_workflow.output, dict):
            enhanced_workflow = base_workflow.output.copy()
            enhanced_workflow["metadata"]["enhanced_by_ai"] = True
            enhanced_workflow["name"] = f"AI Enhanced: {base_workflow.output.get('name', '')}"
            
            return NodeExecutionResult(
                success=True,
                output=enhanced_workflow
            )
        else:
            return base_workflow
    
    def _get_node_description(self, node_type: str) -> str:
        """Get human-readable description of a node type."""
        descriptions = {
            "start_trigger": "Start trigger - Manually starts workflow execution",
            "webhook_trigger": "Webhook trigger - Triggers workflow via HTTP requests",
            "agent_action": "AI Agent - Executes AI agents for intelligent processing",
            "script_execution": "Script Execution - Runs local scripts (bash, node, python)",
            "content_generator": "Content Generator - Creates media content using AI",
            "social_publisher": "Social Publisher - Publishes content to social platforms",
            "media_analyzer": "Media Analyzer - Analyzes media performance and engagement"
        }
        return descriptions.get(node_type, f"Node type: {node_type}")
    
    async def suggest_improvements(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze workflow and suggest improvements.
        
        Args:
            workflow_data: Workflow definition
            
        Returns:
            Improvement suggestions
        """
        suggestions = []
        
        nodes = workflow_data.get("nodes", [])
        edges = workflow_data.get("edges", [])
        
        # Analyze workflow structure
        if not nodes:
            suggestions.append("Add at least one trigger node")
        
        # Check for missing error handling
        has_error_handling = any(
            node.get("data", {}).get("error_handling", False)
            for node in nodes
        )
        if not has_error_handling:
            suggestions.append("Add error handling and retry logic")
        
        # Check for optimization opportunities
        agent_nodes = [n for n in nodes if n.get("type") == "agent_action"]
        if len(agent_nodes) > 1:
            suggestions.append("Consider combining sequential agent operations into parallel processing")
        
        # Check for missing validation
        validation_nodes = [
            n for n in nodes 
            if "validation" in n.get("data", {}).get("script_content", "").lower()
        ]
        if not validation_nodes:
            suggestions.append("Add input validation nodes before processing nodes")
        
        return {
            "suggestions": suggestions,
            "analysis": f"Workflow has {len(nodes)} nodes and {len(edges)} edges"
        }
    
    async def get_generation_history(self, context: NodeContext) -> List[Dict[str, Any]]:
        """
        Get workflow generation history.
        
        Args:
            context: Execution context with user_id and organization_id
            
        Returns:
            Generation history for the user/organization
        """
        return self.generation_history
