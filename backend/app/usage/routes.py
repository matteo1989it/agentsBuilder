"""
Usage and cost tracking API routes.

Provides endpoints for:
- Usage summaries and breakdowns
- Cost tracking by user, agent, model
- Budget configuration and status
- Daily/weekly/monthly trends
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field

from app.auth.dependencies import require_auth, require_admin
from app.utils.database import get_mongodb
from app.usage.service import UsageService, get_usage_service
from app.usage.models import (
    UsageSummary,
    UserUsageSummary,
    AgentUsageSummary,
    DailyUsage,
    BudgetConfig,
    BudgetStatus,
    CostSummary,
)

router = APIRouter(prefix="/api/usage", tags=["usage"])


# Request Models

class BudgetConfigRequest(BaseModel):
    """Request to set budget configuration."""
    monthly_limit_usd: Optional[float] = Field(default=None, ge=0, description="Monthly spending limit in USD")
    daily_limit_usd: Optional[float] = Field(default=None, ge=0, description="Daily spending limit in USD")
    alert_threshold_percent: float = Field(default=80.0, ge=0, le=100, description="Alert threshold percentage")


# Helper to get usage service

async def get_service(db: AsyncIOMotorDatabase = Depends(get_mongodb)) -> UsageService:
    """Get usage service instance."""
    return get_usage_service(db)


# Endpoints

@router.get("/summary", response_model=UsageSummary)
async def get_usage_summary(
    days: int = Query(default=30, ge=1, le=365, description="Number of days to include"),
    current_user: Dict[str, Any] = Depends(require_auth),
    service: UsageService = Depends(get_service)
):
    """
    Get usage summary for the organization.

    Returns overall usage statistics with breakdowns by provider and model.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User has no organization"
        )

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    return await service.get_summary(org_id, start_date, end_date)


@router.get("/by-user", response_model=List[UserUsageSummary])
async def get_usage_by_user(
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(require_auth),
    service: UsageService = Depends(get_service)
):
    """
    Get usage breakdown by user.

    Returns top users by cost, useful for identifying heavy users.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    return await service.get_usage_by_user(org_id, start_date, end_date, limit)


@router.get("/by-agent", response_model=List[AgentUsageSummary])
async def get_usage_by_agent(
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(require_auth),
    service: UsageService = Depends(get_service)
):
    """
    Get usage breakdown by agent.

    Returns top agents by cost, useful for identifying expensive agents.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    return await service.get_usage_by_agent(org_id, start_date, end_date, limit)


@router.get("/daily", response_model=List[DailyUsage])
async def get_daily_usage(
    days: int = Query(default=30, ge=1, le=90),
    current_user: Dict[str, Any] = Depends(require_auth),
    service: UsageService = Depends(get_service)
):
    """
    Get daily usage for the past N days.

    Returns cost, requests, and tokens per day for charting.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    return await service.get_daily_usage(org_id, days)


@router.get("/budget", response_model=BudgetStatus)
async def get_budget_status(
    current_user: Dict[str, Any] = Depends(require_auth),
    service: UsageService = Depends(get_service)
):
    """
    Get current budget status.

    Returns current spending against configured limits.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    return await service.get_budget_status(org_id)


@router.get("/budget/config", response_model=Optional[BudgetConfig])
async def get_budget_config(
    current_user: Dict[str, Any] = Depends(require_admin),
    service: UsageService = Depends(get_service)
):
    """
    Get budget configuration (admin only).
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    return await service.get_budget_config(org_id)


@router.put("/budget/config", response_model=BudgetConfig)
async def set_budget_config(
    config: BudgetConfigRequest,
    current_user: Dict[str, Any] = Depends(require_admin),
    service: UsageService = Depends(get_service)
):
    """
    Set budget configuration (admin only).

    Configure monthly/daily spending limits and alert thresholds.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    return await service.set_budget_config(
        org_id=org_id,
        monthly_limit=config.monthly_limit_usd,
        daily_limit=config.daily_limit_usd,
        alert_threshold=config.alert_threshold_percent
    )


@router.get("/current-month", response_model=CostSummary)
async def get_current_month_usage(
    current_user: Dict[str, Any] = Depends(require_auth),
    service: UsageService = Depends(get_service)
):
    """
    Get usage for the current calendar month.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    now = datetime.utcnow()
    start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    summary = await service.get_summary(org_id, start_date, now)
    return summary.summary


@router.get("/today", response_model=CostSummary)
async def get_today_usage(
    current_user: Dict[str, Any] = Depends(require_auth),
    service: UsageService = Depends(get_service)
):
    """
    Get usage for today.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User has no organization")

    now = datetime.utcnow()
    start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)

    summary = await service.get_summary(org_id, start_date, now)
    return summary.summary


@router.get("/my-usage", response_model=CostSummary)
async def get_my_usage(
    days: int = Query(default=30, ge=1, le=365),
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get usage for the current user only.
    """
    user_id = current_user.get("_id") or current_user.get("id")
    org_id = current_user.get("org_id")

    if not user_id or not org_id:
        raise HTTPException(status_code=400, detail="Invalid user context")

    from bson import ObjectId

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    pipeline = [
        {"$match": {
            "org_id": ObjectId(org_id),
            "user_id": ObjectId(user_id),
            "created_at": {"$gte": start_date, "$lte": end_date}
        }},
        {"$group": {
            "_id": None,
            "total_cost": {"$sum": "$cost_usd"},
            "total_requests": {"$sum": 1},
            "total_tokens": {"$sum": "$total_tokens"},
            "prompt_tokens": {"$sum": "$prompt_tokens"},
            "completion_tokens": {"$sum": "$completion_tokens"},
            "successful": {"$sum": {"$cond": ["$success", 1, 0]}},
            "failed": {"$sum": {"$cond": ["$success", 0, 1]}},
            "avg_latency": {"$avg": "$latency_ms"}
        }}
    ]

    results = await db.usage_records.aggregate(pipeline).to_list(1)
    r = results[0] if results else {}

    return CostSummary(
        total_cost_usd=r.get("total_cost", 0.0),
        total_requests=r.get("total_requests", 0),
        total_tokens=r.get("total_tokens", 0),
        prompt_tokens=r.get("prompt_tokens", 0),
        completion_tokens=r.get("completion_tokens", 0),
        successful_requests=r.get("successful", 0),
        failed_requests=r.get("failed", 0),
        avg_latency_ms=r.get("avg_latency")
    )
