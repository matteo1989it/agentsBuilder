"""
Agent data models.

Schema based on CLAUDE.md specification:
- type: "single" | "workflow"
- model_config: Provider, model, temperature, etc.
- tools: MCP servers, functions, APIs
- workflow: Multi-agent workflow steps
- rag_enabled: RAG document support
- Variables: required and optional user variables
"""
from datetime import datetime
from typing import Optional, Dict, List, Any
from pydantic import BaseModel, Field
from bson import ObjectId


class ModelConfig(BaseModel):
    """LLM model configuration."""
    provider: str = Field(..., pattern="^(openai|anthropic|ollama)$", description="Model provider")
    model: str = Field(..., description="Model name (e.g., gpt-4, claude-3-opus)")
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


class AgentBase(BaseModel):
    """Base agent model with common fields."""
    name: str = Field(..., min_length=1, max_length=255)
    type: str = Field(..., pattern="^(single|workflow)$", description="Agent type")
    system_prompt_template: str = Field(..., description="System prompt with variable placeholders")
    model_config_data: ModelConfig = Field(..., alias="model_config")
    tools: List[ToolConfig] = Field(default_factory=list)
    tool_use_config: ToolUseConfig = Field(default_factory=ToolUseConfig)
    memory_config: MemoryConfig = Field(default_factory=MemoryConfig)
    workflow: List[WorkflowStep] = Field(default_factory=list)
    rag_enabled: bool = Field(default=False)
    document_ids: List[str] = Field(default_factory=list)
    agent_variables: Dict[str, Any] = Field(default_factory=dict)
    required_user_variables: List[str] = Field(default_factory=list)
    optional_user_variables: List[str] = Field(default_factory=list)


class AgentCreate(AgentBase):
    """Model for creating a new agent."""
    org_id: str = Field(..., description="Organization ID")


class AgentUpdate(BaseModel):
    """Model for updating an agent."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    system_prompt_template: Optional[str] = None
    model_config_data: Optional[ModelConfig] = Field(None, alias="model_config")
    tools: Optional[List[ToolConfig]] = None
    tool_use_config: Optional[ToolUseConfig] = None
    memory_config: Optional[MemoryConfig] = None
    workflow: Optional[List[WorkflowStep]] = None
    rag_enabled: Optional[bool] = None
    document_ids: Optional[List[str]] = None
    agent_variables: Optional[Dict[str, Any]] = None
    required_user_variables: Optional[List[str]] = None
    optional_user_variables: Optional[List[str]] = None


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
            "example": {
                "_id": "507f1f77bcf86cd799439011",
                "org_id": "507f1f77bcf86cd799439012",
                "name": "Social Analytics Expert",
                "type": "single",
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
                "workflow": [],
                "rag_enabled": False,
                "document_ids": [],
                "agent_variables": {
                    "agent_specialty": "social media analytics"
                },
                "required_user_variables": ["name", "instagram_profile_id"],
                "optional_user_variables": ["industry", "target_audience"],
                "created_at": "2025-01-09T00:00:00Z",
                "created_by": "507f1f77bcf86cd799439013"
            }
        }
    }


class AgentInDB(Agent):
    """Agent model as stored in database."""
    pass
