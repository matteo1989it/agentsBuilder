"""
Usage tracking service.

Provides methods for:
- Recording individual usage events
- Aggregating usage by various dimensions
- Budget monitoring
- Cost calculations
"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import litellm

from app.usage.models import (
    UsageRecord,
    UsageRecordCreate,
    UsageType,
    CostSummary,
    UsageSummary,
    UserUsageSummary,
    AgentUsageSummary,
    DailyUsage,
    BudgetConfig,
    BudgetStatus,
)

logger = logging.getLogger(__name__)

# Singleton instance
_usage_service: Optional["UsageService"] = None


class UsageService:
    """
    Service for tracking and aggregating LLM usage and costs.

    Uses MongoDB for persistence with indexes on:
    - org_id, created_at (for time-based queries)
    - user_id, agent_id (for breakdown queries)
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        """
        Initialize usage service.

        Args:
            db: MongoDB database instance
        """
        self.db = db
        self.collection = db.usage_records
        self.budgets_collection = db.budget_configs

    async def ensure_indexes(self):
        """Create necessary indexes for efficient queries."""
        await self.collection.create_index([("org_id", 1), ("created_at", -1)])
        await self.collection.create_index([("user_id", 1), ("created_at", -1)])
        await self.collection.create_index([("agent_id", 1), ("created_at", -1)])
        await self.collection.create_index([("provider", 1), ("model", 1)])
        await self.collection.create_index("created_at", expireAfterSeconds=90 * 24 * 3600)  # 90 days TTL
        logger.info("Usage tracking indexes created")

    async def record_usage(self, record: UsageRecordCreate) -> str:
        """
        Record a single usage event.

        Args:
            record: Usage record data

        Returns:
            Inserted record ID
        """
        doc = {
            "org_id": ObjectId(record.org_id) if record.org_id else None,
            "user_id": ObjectId(record.user_id) if record.user_id else None,
            "agent_id": ObjectId(record.agent_id) if record.agent_id else None,
            "conversation_id": ObjectId(record.conversation_id) if record.conversation_id else None,
            "workflow_id": ObjectId(record.workflow_id) if record.workflow_id else None,
            "provider": record.provider,
            "model": record.model,
            "usage_type": record.usage_type.value,
            "prompt_tokens": record.prompt_tokens,
            "completion_tokens": record.completion_tokens,
            "total_tokens": record.total_tokens,
            "cost_usd": record.cost_usd,
            "latency_ms": record.latency_ms,
            "success": record.success,
            "error": record.error,
            "metadata": record.metadata,
            "created_at": datetime.utcnow(),
        }

        result = await self.collection.insert_one(doc)
        logger.debug(f"Recorded usage: {record.model} - {record.total_tokens} tokens, ${record.cost_usd:.6f}")

        # Check budget after recording
        if record.org_id:
            await self._check_budget_alert(record.org_id)

        return str(result.inserted_id)

    def calculate_cost(self, model: str, response: Any) -> float:
        """
        Calculate cost for a completion response.

        Args:
            model: Model name/string
            response: LiteLLM completion response

        Returns:
            Cost in USD
        """
        try:
            cost = litellm.completion_cost(completion_response=response)
            return cost if cost else 0.0
        except Exception as e:
            logger.warning(f"Could not calculate cost for {model}: {e}")
            return 0.0

    async def get_summary(
        self,
        org_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> UsageSummary:
        """
        Get usage summary for an organization.

        Args:
            org_id: Organization ID
            start_date: Start of period (default: 30 days ago)
            end_date: End of period (default: now)

        Returns:
            Usage summary with breakdowns
        """
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=30)

        org_oid = ObjectId(org_id)

        # Base query
        match = {
            "org_id": org_oid,
            "created_at": {"$gte": start_date, "$lte": end_date}
        }

        # Overall summary
        pipeline = [
            {"$match": match},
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

        results = await self.collection.aggregate(pipeline).to_list(1)
        overall = results[0] if results else {}

        summary = CostSummary(
            total_cost_usd=overall.get("total_cost", 0.0),
            total_requests=overall.get("total_requests", 0),
            total_tokens=overall.get("total_tokens", 0),
            prompt_tokens=overall.get("prompt_tokens", 0),
            completion_tokens=overall.get("completion_tokens", 0),
            successful_requests=overall.get("successful", 0),
            failed_requests=overall.get("failed", 0),
            avg_latency_ms=overall.get("avg_latency")
        )

        # By provider
        by_provider = await self._aggregate_by_field(match, "provider")

        # By model
        by_model = await self._aggregate_by_field(match, "model")

        return UsageSummary(
            period_start=start_date,
            period_end=end_date,
            summary=summary,
            by_provider=by_provider,
            by_model=by_model
        )

    async def _aggregate_by_field(
        self,
        match: Dict[str, Any],
        field: str
    ) -> Dict[str, CostSummary]:
        """Aggregate usage by a specific field."""
        pipeline = [
            {"$match": match},
            {"$group": {
                "_id": f"${field}",
                "total_cost": {"$sum": "$cost_usd"},
                "total_requests": {"$sum": 1},
                "total_tokens": {"$sum": "$total_tokens"},
                "prompt_tokens": {"$sum": "$prompt_tokens"},
                "completion_tokens": {"$sum": "$completion_tokens"},
                "successful": {"$sum": {"$cond": ["$success", 1, 0]}},
                "failed": {"$sum": {"$cond": ["$success", 0, 1]}},
                "avg_latency": {"$avg": "$latency_ms"}
            }},
            {"$sort": {"total_cost": -1}}
        ]

        results = await self.collection.aggregate(pipeline).to_list(50)

        return {
            r["_id"]: CostSummary(
                total_cost_usd=r["total_cost"],
                total_requests=r["total_requests"],
                total_tokens=r["total_tokens"],
                prompt_tokens=r["prompt_tokens"],
                completion_tokens=r["completion_tokens"],
                successful_requests=r["successful"],
                failed_requests=r["failed"],
                avg_latency_ms=r.get("avg_latency")
            )
            for r in results if r["_id"]
        }

    async def get_usage_by_user(
        self,
        org_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 20
    ) -> List[UserUsageSummary]:
        """Get usage breakdown by user."""
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=30)

        org_oid = ObjectId(org_id)

        pipeline = [
            {"$match": {
                "org_id": org_oid,
                "created_at": {"$gte": start_date, "$lte": end_date},
                "user_id": {"$ne": None}
            }},
            {"$group": {
                "_id": "$user_id",
                "total_cost": {"$sum": "$cost_usd"},
                "total_requests": {"$sum": 1},
                "total_tokens": {"$sum": "$total_tokens"},
                "prompt_tokens": {"$sum": "$prompt_tokens"},
                "completion_tokens": {"$sum": "$completion_tokens"},
                "successful": {"$sum": {"$cond": ["$success", 1, 0]}},
                "failed": {"$sum": {"$cond": ["$success", 0, 1]}},
                "avg_latency": {"$avg": "$latency_ms"}
            }},
            {"$sort": {"total_cost": -1}},
            {"$limit": limit}
        ]

        results = await self.collection.aggregate(pipeline).to_list(limit)

        # Get user details
        user_ids = [r["_id"] for r in results]
        users = {}
        async for u in self.db.users.find({"_id": {"$in": user_ids}}, {"email": 1, "name": 1}):
            users[u["_id"]] = {"email": u.get("email"), "name": u.get("name")}

        return [
            UserUsageSummary(
                user_id=str(r["_id"]),
                user_email=users.get(r["_id"], {}).get("email"),
                user_name=users.get(r["_id"], {}).get("name"),
                summary=CostSummary(
                    total_cost_usd=r["total_cost"],
                    total_requests=r["total_requests"],
                    total_tokens=r["total_tokens"],
                    prompt_tokens=r["prompt_tokens"],
                    completion_tokens=r["completion_tokens"],
                    successful_requests=r["successful"],
                    failed_requests=r["failed"],
                    avg_latency_ms=r.get("avg_latency")
                )
            )
            for r in results
        ]

    async def get_usage_by_agent(
        self,
        org_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 20
    ) -> List[AgentUsageSummary]:
        """Get usage breakdown by agent."""
        if not end_date:
            end_date = datetime.utcnow()
        if not start_date:
            start_date = end_date - timedelta(days=30)

        org_oid = ObjectId(org_id)

        pipeline = [
            {"$match": {
                "org_id": org_oid,
                "created_at": {"$gte": start_date, "$lte": end_date},
                "agent_id": {"$ne": None}
            }},
            {"$group": {
                "_id": "$agent_id",
                "total_cost": {"$sum": "$cost_usd"},
                "total_requests": {"$sum": 1},
                "total_tokens": {"$sum": "$total_tokens"},
                "prompt_tokens": {"$sum": "$prompt_tokens"},
                "completion_tokens": {"$sum": "$completion_tokens"},
                "successful": {"$sum": {"$cond": ["$success", 1, 0]}},
                "failed": {"$sum": {"$cond": ["$success", 0, 1]}},
                "avg_latency": {"$avg": "$latency_ms"}
            }},
            {"$sort": {"total_cost": -1}},
            {"$limit": limit}
        ]

        results = await self.collection.aggregate(pipeline).to_list(limit)

        # Get agent details
        agent_ids = [r["_id"] for r in results]
        agents = {}
        async for a in self.db.agents.find({"_id": {"$in": agent_ids}}, {"name": 1}):
            agents[a["_id"]] = a.get("name")

        return [
            AgentUsageSummary(
                agent_id=str(r["_id"]),
                agent_name=agents.get(r["_id"]),
                summary=CostSummary(
                    total_cost_usd=r["total_cost"],
                    total_requests=r["total_requests"],
                    total_tokens=r["total_tokens"],
                    prompt_tokens=r["prompt_tokens"],
                    completion_tokens=r["completion_tokens"],
                    successful_requests=r["successful"],
                    failed_requests=r["failed"],
                    avg_latency_ms=r.get("avg_latency")
                )
            )
            for r in results
        ]

    async def get_daily_usage(
        self,
        org_id: str,
        days: int = 30
    ) -> List[DailyUsage]:
        """Get daily usage for the past N days."""
        org_oid = ObjectId(org_id)
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        pipeline = [
            {"$match": {
                "org_id": org_oid,
                "created_at": {"$gte": start_date}
            }},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "cost": {"$sum": "$cost_usd"},
                "requests": {"$sum": 1},
                "tokens": {"$sum": "$total_tokens"}
            }},
            {"$sort": {"_id": 1}}
        ]

        results = await self.collection.aggregate(pipeline).to_list(days + 1)
        result_map = {r["_id"]: r for r in results}

        # Fill in missing dates
        daily = []
        current = start_date
        while current <= end_date:
            date_str = current.strftime("%Y-%m-%d")
            r = result_map.get(date_str, {})
            daily.append(DailyUsage(
                date=date_str,
                cost_usd=r.get("cost", 0.0),
                requests=r.get("requests", 0),
                tokens=r.get("tokens", 0)
            ))
            current += timedelta(days=1)

        return daily

    # Budget Management

    async def get_budget_config(self, org_id: str) -> Optional[BudgetConfig]:
        """Get budget configuration for an organization."""
        doc = await self.budgets_collection.find_one({"org_id": ObjectId(org_id)})
        if doc:
            doc["_id"] = str(doc["_id"])
            doc["org_id"] = str(doc["org_id"])
            return BudgetConfig(**doc)
        return None

    async def set_budget_config(
        self,
        org_id: str,
        monthly_limit: Optional[float] = None,
        daily_limit: Optional[float] = None,
        alert_threshold: float = 80.0
    ) -> BudgetConfig:
        """Set or update budget configuration."""
        org_oid = ObjectId(org_id)

        doc = {
            "org_id": org_oid,
            "monthly_limit_usd": monthly_limit,
            "daily_limit_usd": daily_limit,
            "alert_threshold_percent": alert_threshold,
            "enabled": True,
            "updated_at": datetime.utcnow()
        }

        await self.budgets_collection.update_one(
            {"org_id": org_oid},
            {"$set": doc, "$setOnInsert": {"created_at": datetime.utcnow()}},
            upsert=True
        )

        return await self.get_budget_config(org_id)

    async def get_budget_status(self, org_id: str) -> BudgetStatus:
        """Get current budget status."""
        config = await self.get_budget_config(org_id)
        org_oid = ObjectId(org_id)

        now = datetime.utcnow()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        # Get monthly usage
        monthly_pipeline = [
            {"$match": {"org_id": org_oid, "created_at": {"$gte": month_start}}},
            {"$group": {"_id": None, "total": {"$sum": "$cost_usd"}}}
        ]
        monthly_result = await self.collection.aggregate(monthly_pipeline).to_list(1)
        monthly_used = monthly_result[0]["total"] if monthly_result else 0.0

        # Get daily usage
        daily_pipeline = [
            {"$match": {"org_id": org_oid, "created_at": {"$gte": day_start}}},
            {"$group": {"_id": None, "total": {"$sum": "$cost_usd"}}}
        ]
        daily_result = await self.collection.aggregate(daily_pipeline).to_list(1)
        daily_used = daily_result[0]["total"] if daily_result else 0.0

        status = BudgetStatus(
            monthly_used_usd=monthly_used,
            daily_used_usd=daily_used
        )

        if config:
            if config.monthly_limit_usd:
                status.monthly_limit_usd = config.monthly_limit_usd
                status.monthly_remaining_usd = max(0, config.monthly_limit_usd - monthly_used)
                status.monthly_percent_used = (monthly_used / config.monthly_limit_usd) * 100

            if config.daily_limit_usd:
                status.daily_limit_usd = config.daily_limit_usd
                status.daily_remaining_usd = max(0, config.daily_limit_usd - daily_used)
                status.daily_percent_used = (daily_used / config.daily_limit_usd) * 100

            # Check if alert should be triggered
            if config.monthly_limit_usd:
                status.alert_triggered = (monthly_used / config.monthly_limit_usd * 100) >= config.alert_threshold_percent

        return status

    async def _check_budget_alert(self, org_id: str):
        """Check if budget alert should be triggered."""
        status = await self.get_budget_status(org_id)
        if status.alert_triggered:
            logger.warning(f"Budget alert: Organization {org_id} has used {status.monthly_percent_used:.1f}% of monthly budget")
            # TODO: Send notification (email, webhook, etc.)


def get_usage_service(db: AsyncIOMotorDatabase) -> UsageService:
    """Get or create usage service instance."""
    global _usage_service
    if _usage_service is None:
        _usage_service = UsageService(db)
    return _usage_service
