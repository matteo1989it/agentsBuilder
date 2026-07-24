"""
Agent data models.

Schema based on CLAUDE.md specification:
- type: "simple" | "workflow"
- model_config: Provider, model, temperature, etc.
- tools: MCP servers, functions, APIs
- workflow_config: Multi-agent workflow patterns (Chain, Parallel, Router, etc.)
- rag_enabled: RAG document support
- Variables: required and optional user variables

Workflow Patterns (via fast-agent):
- chain: Sequential agent execution (A → B → C)
- parallel: Fan-out/fan-in pattern
- router: LLM-based intelligent routing
- orchestrator: Task decomposition and coordination
- evaluator_optimizer: Generate-evaluate-refine loop
- agents_as_tools: Hierarchical agent orchestration
"""
from datetime import datetime
from typing import Optional, Dict, List, Any, Literal
from pydantic import BaseModel, Field, field_validator
from bson import ObjectId


# Workflow pattern types
WorkflowPattern = Literal[
    "chain",
    "parallel",
    "router",
    "orchestrator",
    "evaluator_optimizer",
    "agents_as_tools"
]


class ModelConfig(BaseModel):
    """LLM model configuration (supports 100+ providers via LiteLLM)."""
    provider: str = Field(..., description="Model provider (openai, anthropic, ollama, groq, azure, etc.)")
    model: str = Field(..., description="Model name (e.g., gpt-4-turbo, claude-3-opus, llama2)")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Sampling temperature")
    max_tokens: Optional[int] = Field(default=None, ge=1, description="Maximum tokens to generate")

    model_config = {
        "json_schema_extra": {
            "example": {
                "provider": "openai",
                "model": "gpt-4-turbo-preview",
                "temperature": 0.7,
                "max_tokens": 2048
            }
        }
    }


class ToolConfig(BaseModel):
    """Tool configuration for agents."""
    type: str = Field(..., pattern="^(mcp_server|function|api)$", description="Tool type")
    name: str = Field(..., description="Tool name")
    config: Dict[str, Any] = Field(default_factory=dict, description="Tool-specific configuration")

    model_config = {
        "json_schema_extra": {
            "example": {
                "type": "mcp_server",
                "name": "social_analytics",
                "config": {"url": "http://mcp-social:8000"}
            }
        }
    }


class WorkflowStep(BaseModel):
    """Workflow step for multi-agent workflows."""
    agent_id: str = Field(..., description="Agent ID to execute")
    condition: Optional[str] = Field(None, description="Python expression for conditional execution")
    tools: List[str] = Field(default_factory=list, description="Tool names to use in this step")
    output_variables: Dict[str, str] = Field(
        default_factory=dict,
        description="Variables to extract from step output"
    )


class MemoryConfig(BaseModel):
    """Memory configuration for agents."""
    strategy: str = Field(default="window", description="Memory strategy (window/summary)")
    window_size: int = Field(default=10, ge=1, description="Number of messages to retain")
    include_system: bool = Field(default=True, description="Include system prompt in memory")


class ToolUseConfig(BaseModel):
    """Tool use controls for agents."""
    enabled: bool = Field(default=True, description="Whether tools are enabled")
    allowlist: List[str] = Field(default_factory=list, description="Allowed tool names")


# =============================================================================
# Workflow Configuration Models (for multi-agent patterns via fast-agent)
# =============================================================================

class ChainConfig(BaseModel):
    """Configuration for Chain workflow pattern.

    Executes agents sequentially: A → B → C
    Each agent's output becomes the next agent's input.
    """
    sequence: List[str] = Field(..., min_length=2, description="Agent IDs in execution order")
    cumulative: bool = Field(
        default=False,
        description="If True, each agent sees all previous outputs; if False, only the last output"
    )


class ParallelConfig(BaseModel):
    """Configuration for Parallel workflow pattern.

    Fan-out: Same input sent to multiple agents simultaneously.
    Fan-in: Results combined by aggregator agent (optional).
    """
    fan_out: List[str] = Field(..., min_length=2, description="Agent IDs for parallel execution")
    fan_in: Optional[str] = Field(None, description="Aggregator agent ID (optional)")
    include_request: bool = Field(
        default=True,
        description="Include original request in fan-in context"
    )


class RouterConfig(BaseModel):
    """Configuration for Router workflow pattern.

    LLM decides which agent should handle the request based on content.
    """
    agents: List[str] = Field(..., min_length=2, description="Agent IDs to route between")
    routing_instruction: Optional[str] = Field(
        None,
        description="Custom instruction for routing decisions"
    )
    model: Optional[str] = Field(
        None,
        description="Model to use for routing (defaults to workflow model)"
    )


class OrchestratorConfig(BaseModel):
    """Configuration for Orchestrator workflow pattern.

    LLM breaks down complex tasks into subtasks and coordinates agents.
    """
    agents: List[str] = Field(..., min_length=2, description="Agent IDs available for orchestration")
    plan_type: Literal["full", "iterative"] = Field(
        default="full",
        description="'full' plans upfront, 'iterative' plans step by step"
    )
    plan_iterations: int = Field(
        default=5,
        ge=1,
        description="Maximum planning iterations"
    )
    instruction: Optional[str] = Field(
        None,
        description="Custom instruction for the orchestrator"
    )


class EvaluatorOptimizerConfig(BaseModel):
    """Configuration for Evaluator-Optimizer workflow pattern.

    Generate-evaluate-refine loop until quality threshold is met.
    """
    generator: str = Field(..., description="Agent ID for content generation")
    evaluator: str = Field(..., description="Agent ID for quality evaluation")
    min_rating: Literal["ACCEPTABLE", "GOOD", "EXCELLENT"] = Field(
        default="GOOD",
        description="Minimum quality rating to accept"
    )
    max_refinements: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum refinement iterations"
    )
    refinement_instruction: Optional[str] = Field(
        None,
        description="Custom instruction for refinement guidance"
    )


class AgentsAsToolsConfig(BaseModel):
    """Configuration for Agents-as-Tools workflow pattern.

    One coordinator agent orchestrates child agents as callable tools.
    """
    coordinator_instruction: str = Field(
        ...,
        description="Instruction for the coordinator agent"
    )
    child_agents: List[str] = Field(
        ...,
        min_length=1,
        description="Agent IDs to expose as tools"
    )
    history_mode: Literal["scratch", "fork", "fork_and_merge"] = Field(
        default="fork",
        description="How child agents handle conversation history"
    )
    max_parallel: int = Field(
        default=10,
        ge=1,
        description="Maximum parallel tool calls"
    )


class WorkflowConfig(BaseModel):
    """Configuration for workflow agents.

    Defines the multi-agent orchestration pattern and its parameters.
    Only one pattern config should be set based on the pattern type.
    """
    pattern: WorkflowPattern = Field(..., description="Workflow pattern type")

    # Pattern-specific configurations (only one should be set)
    chain: Optional[ChainConfig] = Field(None, description="Chain pattern config")
    parallel: Optional[ParallelConfig] = Field(None, description="Parallel pattern config")
    router: Optional[RouterConfig] = Field(None, description="Router pattern config")
    orchestrator: Optional[OrchestratorConfig] = Field(None, description="Orchestrator pattern config")
    evaluator_optimizer: Optional[EvaluatorOptimizerConfig] = Field(
        None,
        description="Evaluator-Optimizer pattern config"
    )
    agents_as_tools: Optional[AgentsAsToolsConfig] = Field(
        None,
        description="Agents-as-Tools pattern config"
    )

    # Common workflow settings
    model: Optional[str] = Field(
        None,
        description="Model for workflow orchestration (provider.model format)"
    )
    timeout_seconds: int = Field(
        default=300,
        ge=30,
        description="Maximum execution time for the workflow"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "pattern": "chain",
                    "chain": {
                        "sequence": ["researcher_id", "writer_id", "editor_id"],
                        "cumulative": True
                    }
                },
                {
                    "pattern": "parallel",
                    "parallel": {
                        "fan_out": ["translator_fr", "translator_de", "translator_es"],
                        "fan_in": "aggregator_id"
                    }
                },
                {
                    "pattern": "router",
                    "router": {
                        "agents": ["technical_support", "sales", "general"],
                        "routing_instruction": "Route based on user intent"
                    }
                }
            ]
        }
    }


class AgentBase(BaseModel):
    """Base agent model with common fields."""
    name: str = Field(..., min_length=1, max_length=255)
    type: str = Field(
        ...,
        description="Agent type: 'simple' for single agents, 'workflow' for multi-agent patterns"
    )
    system_prompt_template: str = Field(
        default="",
        description="System prompt with variable placeholders (required for simple agents)"
    )
    model_config_data: ModelConfig = Field(..., alias="model_config")
    tools: List[ToolConfig] = Field(default_factory=list)
    tool_use_config: ToolUseConfig = Field(default_factory=ToolUseConfig)
    memory_config: MemoryConfig = Field(default_factory=MemoryConfig)

    # Legacy workflow field (deprecated, use workflow_config instead)
    workflow: List[WorkflowStep] = Field(default_factory=list)

    # New workflow configuration for multi-agent patterns
    workflow_config: Optional[WorkflowConfig] = Field(
        None,
        description="Workflow configuration (required for workflow agents)"
    )

    rag_enabled: bool = Field(default=False)
    document_ids: List[str] = Field(default_factory=list)
    agent_variables: Dict[str, Any] = Field(default_factory=dict)
    required_user_variables: List[str] = Field(default_factory=list)
    optional_user_variables: List[str] = Field(default_factory=list)

    @field_validator('type')
    @classmethod
    def normalize_and_validate_type(cls, v: str) -> str:
        """Normalize 'single' to 'simple' and validate agent type."""
        # Normalize legacy 'single' to 'simple'
        if v == 'single':
            v = 'simple'
        # Validate
        if v not in ('simple', 'workflow'):
            raise ValueError(f"Agent type must be 'simple' or 'workflow', got '{v}'")
        return v


class AgentCreate(AgentBase):
    """Model for creating a new agent."""
    org_id: str = Field(..., description="Organization ID")


class AgentUpdate(BaseModel):
    """Model for updating an agent."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    type: Optional[str] = Field(None)
    system_prompt_template: Optional[str] = None
    model_config_data: Optional[ModelConfig] = Field(None, alias="model_config")
    tools: Optional[List[ToolConfig]] = None
    tool_use_config: Optional[ToolUseConfig] = None
    memory_config: Optional[MemoryConfig] = None
    workflow: Optional[List[WorkflowStep]] = None
    workflow_config: Optional[WorkflowConfig] = None
    rag_enabled: Optional[bool] = None
    document_ids: Optional[List[str]] = None
    agent_variables: Optional[Dict[str, Any]] = None
    required_user_variables: Optional[List[str]] = None
    optional_user_variables: Optional[List[str]] = None

    @field_validator('type')
    @classmethod
    def normalize_and_validate_type(cls, v: Optional[str]) -> Optional[str]:
        """Normalize 'single' to 'simple' and validate agent type."""
        if v is None:
            return v
        # Normalize legacy 'single' to 'simple'
        if v == 'single':
            v = 'simple'
        # Validate
        if v not in ('simple', 'workflow'):
            raise ValueError(f"Agent type must be 'simple' or 'workflow', got '{v}'")
        return v


class Agent(AgentBase):
    """Agent model for API responses."""
    id: str = Field(alias="_id")
    org_id: str
    created_at: datetime
    created_by: str = Field(..., description="User ID who created the agent")

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str},
        "json_schema_extra": {
            "examples": [
                {
                    "_id": "507f1f77bcf86cd799439011",
                    "org_id": "507f1f77bcf86cd799439012",
                    "name": "Social Analytics Expert",
                    "type": "simple",
                    "system_prompt_template": "You are {{agent.agent_specialty}} for {{organization.company_name}}.",
                    "model_config": {
                        "provider": "openai",
                        "model": "gpt-4-turbo-preview",
                        "temperature": 0.7
                    },
                    "tools": [
                        {
                            "type": "mcp_server",
                            "name": "social_analytics",
                            "config": {"url": "http://mcp-social:8000"}
                        }
                    ],
                    "workflow_config": None,
                    "rag_enabled": False,
                    "agent_variables": {
                        "agent_specialty": "social media analytics"
                    },
                    "required_user_variables": ["name", "instagram_profile_id"],
                    "created_at": "2025-01-09T00:00:00Z",
                    "created_by": "507f1f77bcf86cd799439013"
                },
                {
                    "_id": "507f1f77bcf86cd799439021",
                    "org_id": "507f1f77bcf86cd799439012",
                    "name": "Content Pipeline",
                    "type": "workflow",
                    "system_prompt_template": "",
                    "model_config": {
                        "provider": "openai",
                        "model": "gpt-4-turbo-preview",
                        "temperature": 0.7
                    },
                    "tools": [],
                    "workflow_config": {
                        "pattern": "chain",
                        "chain": {
                            "sequence": ["researcher_id", "writer_id", "editor_id"],
                            "cumulative": True
                        },
                        "timeout_seconds": 300
                    },
                    "rag_enabled": False,
                    "created_at": "2025-01-09T00:00:00Z",
                    "created_by": "507f1f77bcf86cd799439013"
                }
            ]
        }
    }


class AgentInDB(Agent):
    """Agent model as stored in database."""
    pass
