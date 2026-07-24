"""
Node initialization and registration system.

Sets up the node factory system and registers all available nodes.
"""
import logging
from typing import Dict, Any, List

from .factory import register_node_factory, BaseNodeFactory
from .base import StartTriggerNode, WebhookTriggerNode, AgentActionNode, ScriptExecutionNode
from .media import ContentGeneratorNode, SocialPublisherNode, MediaAnalyzerNode
from .interfaces import NodeConfiguration, NodeCategory

# Import orchestrator for factory registration
WorkflowOrchestratorAgent = None
try:
    from ..agents.orchestrator import WorkflowOrchestratorAgent as WorkflowOrchestratorAgent
    WorkflowOrchestratorAgentAvailable = True
except ImportError:
    WorkflowOrchestratorAgentAvailable = False

logger = logging.getLogger(__name__)


class NodeFactory(BaseNodeFactory):
    """Generic factory for any node class."""
    
    def __init__(self, node_class, node_config: NodeConfiguration):
        super().__init__(node_class, node_config)


def register_core_nodes():
    """Register all core node types with the factory system."""
    logger.info("Registering core nodes...")
    
    # Register Start Trigger Node
    register_node_factory(NodeFactory(
        StartTriggerNode,
        NodeConfiguration(
            type="start_trigger",
            name="Start",
            description="Manually starts workflow execution",
            category=NodeCategory.TRIGGER,
            icon="play",
            color="#10b981",
            tags=["manual", "start", "trigger"],
            input_ports=[],
            output_ports=[
                {"name": "output", "type": "any", "description": "Workflow start data"}
            ]
        )
    ))
    
    # Register Webhook Trigger Node
    register_node_factory(NodeFactory(
        WebhookTriggerNode,
        NodeConfiguration(
            type="webhook_trigger",
            name="Webhook",
            description="Triggers workflow via HTTP webhook",
            category=NodeCategory.TRIGGER,
            icon="webhook",
            color="#3b82f6",
            tags=["webhook", "api", "trigger", "http"],
            input_ports=[
                {"name": "webhook_data", "type": "object", "description": "Webhook request data"}
            ],
            output_ports=[
                {"name": "trigger_data", "type": "object", "description": "Parsed webhook data"}
            ]
        )
    ))
    
    # Register Agent Action Node
    register_node_factory(NodeFactory(
        AgentActionNode,
        NodeConfiguration(
            type="agent_action",
            name="AI Agent",
            description="Executes an AI agent with specified configuration",
            category=NodeCategory.AI,
            icon="bot",
            color="#8b5cf6",
            tags=["agent", "ai", "llm", "conversation"],
            input_ports=[
                {"name": "message", "type": "string", "description": "Message to send to agent"},
                {"name": "context", "type": "object", "description": "Additional context for agent"}
            ],
            output_ports=[
                {"name": "response", "type": "string", "description": "Agent response"},
                {"name": "metadata", "type": "object", "description": "Execution metadata"}
            ]
        )
    ))
    
    # Register Script Execution Node
    register_node_factory(NodeFactory(
        ScriptExecutionNode,
        NodeConfiguration(
            type="script_execution",
            name="Script",
            description="Executes local scripts with secure sandboxing",
            category=NodeCategory.ACTION,
            icon="terminal",
            color="#ef4444",
            tags=["script", "bash", "node", "python", "execution", "code"],
            input_ports=[
                {"name": "input_data", "type": "any", "description": "Data to pass to script"},
                {"name": "environment", "type": "object", "description": "Environment variables"}
            ],
            output_ports=[
                {"name": "stdout", "type": "string", "description": "Script standard output"},
                {"name": "stderr", "type": "string", "description": "Script standard error"},
                {"name": "exit_code", "type": "number", "description": "Script exit code"},
                {"name": "result", "type": "any", "description": "Parsed result (if applicable)"}
            ]
        )
    ))
    
    logger.info(f"Core nodes registered successfully")


def register_media_nodes():
    """Register media industry-specific nodes."""
    register_node_factory(NodeFactory(
        ContentGeneratorNode,
        ContentGeneratorNode({}).config
    ))

    register_node_factory(NodeFactory(
        SocialPublisherNode,
        SocialPublisherNode({}).config
    ))

    register_node_factory(NodeFactory(
        MediaAnalyzerNode,
        MediaAnalyzerNode({}).config
    ))


def register_orchestrator_node():
    """Register the workflow orchestrator agent node."""
    orchestrator_class = WorkflowOrchestratorAgent
    if not WorkflowOrchestratorAgentAvailable or orchestrator_class is None:
        logger.warning("Workflow Orchestrator Agent not available for registration")
        return

    logger.info("Registering Workflow Orchestrator Agent...")

    register_node_factory(NodeFactory(
        orchestrator_class,
        NodeConfiguration(
            type="workflow_orchestrator",
            name="Workflow Orchestrator",
            description="AI-powered workflow creation and management",
            category=NodeCategory.AI,
            icon="brain",
            color="#ec4899",
            tags=["ai", "orchestrator", "automation", "workflow"],
            input_ports=[
                {"name": "description", "type": "string", "description": "Workflow description"},
                {"name": "mode", "type": "string", "description": "Generation mode"},
                {"name": "template_id", "type": "string", "description": "Template ID"},
                {"name": "input_data", "type": "object", "description": "Initial input data"},
                {"name": "organization_id", "type": "string", "description": "Organization ID"},
                {"name": "workspace_id", "type": "string", "description": "Workspace ID"}
            ],
            output_ports=[
                {"name": "workflow", "type": "object", "description": "Generated workflow"},
                {"name": "metadata", "type": "object", "description": "Generation metadata"}
            ]
        )
    ))

    logger.info("Workflow Orchestrator Agent registered successfully")


def initialize_node_system():
    """Initialize the complete node system."""
    logger.info("Initializing node system...")
    
    # Register core nodes
    register_core_nodes()

    # Register orchestrator node
    register_orchestrator_node()
    
    # Register industry-specific nodes
    register_media_nodes()
    
    logger.info("Node system initialization complete")


# Auto-initialize when module is imported
initialize_node_system()
