"""
Usage and cost tracking data models.

Defines schemas for:
- Individual usage records per LLM request
- Aggregated cost summaries
- Budget configurations
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class UsageType(str, Enum):
    """Type of LLM usage."""
    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    AGENT = "agent"
    WORKFLOW = "workflow"


class UsageRecord(BaseModel):
    """
    Individual usage record for a single LLM API call.

    Stored in MongoDB 'usage_records' collection.
    """
    # Identifiers
    id: Optional[str] = Field(default=None, alias="_id")
    org_id: str = Field(..., description="Organization ID")
    user_id: Optional[str] = Field(default=None, description="User ID if applicable")
    agent_id: Optional[str] = Field(default=None, description="Agent ID if applicable")
    conversation_id: Optional[str] = Field(default=None, description="Conversation ID if applicable")
    workflow_id: Optional[str] = Field(default=None, description="Workflow ID if applicable")

    # Request details
    provider: str = Field(..., description="LLM provider (openai, anthropic, etc.)")
    model: str = Field(..., description="Model name")
    usage_type: UsageType = Field(default=UsageType.CHAT, description="Type of usage")

    # Token counts
    prompt_tokens: int = Field(default=0, description="Input tokens")
    completion_tokens: int = Field(default=0, description="Output tokens")
    total_tokens: int = Field(default=0, description="Total tokens")

    # Cost
    cost_usd: float = Field(default=0.0, description="Cost in USD")

    # Timing
    latency_ms: Optional[float] = Field(default=None, description="Request latency in milliseconds")

    # Status
    success: bool = Field(default=True, description="Whether the request succeeded")
    error: Optional[str] = Field(default=None, description="Error message if failed")

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class UsageRecordCreate(BaseModel):
    """Schema for creating a usage record."""
    org_id: str
    user_id: Optional[str] = None
    agent_id: Optional[str] = None
    conversation_id: Optional[str] = None
    workflow_id: Optional[str] = None
    provider: str
    model: str
    usage_type: UsageType = UsageType.CHAT
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: Optional[float] = None
    success: bool = True
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CostSummary(BaseModel):
    """Aggregated cost summary."""
    total_cost_usd: float = Field(default=0.0, description="Total cost in USD")
    total_requests: int = Field(default=0, description="Total number of requests")
    total_tokens: int = Field(default=0, description="Total tokens used")
    prompt_tokens: int = Field(default=0, description="Total input tokens")
    completion_tokens: int = Field(default=0, description="Total output tokens")
    successful_requests: int = Field(default=0, description="Successful requests")
    failed_requests: int = Field(default=0, description="Failed requests")
    avg_latency_ms: Optional[float] = Field(default=None, description="Average latency")


class UsageSummary(BaseModel):
    """Usage summary with period and breakdown."""
    period_start: datetime
    period_end: datetime
    summary: CostSummary
    by_provider: Dict[str, CostSummary] = Field(default_factory=dict)
    by_model: Dict[str, CostSummary] = Field(default_factory=dict)


class UserUsageSummary(BaseModel):
    """Usage summary for a specific user."""
    user_id: str
    user_email: Optional[str] = None
    user_name: Optional[str] = None
    summary: CostSummary


class AgentUsageSummary(BaseModel):
    """Usage summary for a specific agent."""
    agent_id: str
    agent_name: Optional[str] = None
    summary: CostSummary


class DailyUsage(BaseModel):
    """Daily usage data point."""
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    cost_usd: float = 0.0
    requests: int = 0
    tokens: int = 0


class BudgetConfig(BaseModel):
    """Budget configuration for an organization."""
    id: Optional[str] = Field(default=None, alias="_id")
    org_id: str
    monthly_limit_usd: Optional[float] = Field(default=None, description="Monthly spending limit")
    daily_limit_usd: Optional[float] = Field(default=None, description="Daily spending limit")
    alert_threshold_percent: float = Field(default=80.0, description="Alert when this % of budget is used")
    enabled: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True


class BudgetStatus(BaseModel):
    """Current budget status."""
    monthly_limit_usd: Optional[float] = None
    monthly_used_usd: float = 0.0
    monthly_remaining_usd: Optional[float] = None
    monthly_percent_used: Optional[float] = None
    daily_limit_usd: Optional[float] = None
    daily_used_usd: float = 0.0
    daily_remaining_usd: Optional[float] = None
    daily_percent_used: Optional[float] = None
    alert_triggered: bool = False
