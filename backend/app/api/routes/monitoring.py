"""
Monitoring API Routes

Provides endpoints for workflow execution metrics, logs, and analytics.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from pydantic import BaseModel, Field

from app.auth.dependencies import require_auth
from app.utils.database import get_mongodb

router = APIRouter(prefix="/api/monitoring", tags=["monitoring"])


# Response Models
class ExecutionStats(BaseModel):
    """Overall execution statistics"""
    total_executions: int
    successful_executions: int
    failed_executions: int
    success_rate: float
    avg_duration_ms: float
    total_workflows: int
    active_workflows: int
    executions_today: int
    executions_this_week: int


class WorkflowStats(BaseModel):
    """Statistics for a single workflow"""
    workflow_id: str
    workflow_name: str
    total_executions: int
    successful_executions: int
    failed_executions: int
    success_rate: float
    avg_duration_ms: float
    last_execution: Optional[str] = None


class RecentExecution(BaseModel):
    """Recent execution summary"""
    execution_id: str
    workflow_id: str
    workflow_name: str
    status: str
    duration_ms: int
    steps_count: int
    error: Optional[str] = None
    started_at: str
    completed_at: str


class ErrorLog(BaseModel):
    """Error log entry"""
    execution_id: str
    workflow_id: str
    workflow_name: str
    node_id: Optional[str] = None
    node_type: Optional[str] = None
    error_message: str
    timestamp: str


class ExecutionTrend(BaseModel):
    """Execution trend data point"""
    date: str
    total: int
    successful: int
    failed: int


class NodeTypeStats(BaseModel):
    """Statistics by node type"""
    node_type: str
    total_executions: int
    successful: int
    failed: int
    avg_duration_ms: float


# API Endpoints
@router.get("/stats", response_model=ExecutionStats)
async def get_execution_stats(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get overall execution statistics for the organization.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User has no organization"
        )

    org_oid = ObjectId(org_id)
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)

    # Get total executions
    total_executions = await db.workflow_executions.count_documents({"org_id": org_oid})

    # Get successful/failed counts
    successful = await db.workflow_executions.count_documents({
        "org_id": org_oid,
        "status": "completed"
    })
    failed = await db.workflow_executions.count_documents({
        "org_id": org_oid,
        "status": "failed"
    })

    # Calculate success rate
    success_rate = (successful / total_executions * 100) if total_executions > 0 else 0.0

    # Get average duration
    pipeline = [
        {"$match": {"org_id": org_oid}},
        {"$group": {"_id": None, "avg_duration": {"$avg": "$duration_ms"}}}
    ]
    duration_result = await db.workflow_executions.aggregate(pipeline).to_list(1)
    avg_duration = duration_result[0]["avg_duration"] if duration_result else 0.0

    # Get workflow counts
    total_workflows = await db.workflows.count_documents({"org_id": org_oid})
    active_workflows = await db.workflows.count_documents({
        "org_id": org_oid,
        "enabled": True
    })

    # Get executions today
    executions_today = await db.workflow_executions.count_documents({
        "org_id": org_oid,
        "started_at": {"$gte": today_start}
    })

    # Get executions this week
    executions_week = await db.workflow_executions.count_documents({
        "org_id": org_oid,
        "started_at": {"$gte": week_start}
    })

    return ExecutionStats(
        total_executions=total_executions,
        successful_executions=successful,
        failed_executions=failed,
        success_rate=round(success_rate, 2),
        avg_duration_ms=round(avg_duration or 0, 2),
        total_workflows=total_workflows,
        active_workflows=active_workflows,
        executions_today=executions_today,
        executions_this_week=executions_week
    )


@router.get("/workflows", response_model=List[WorkflowStats])
async def get_workflow_stats(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get execution statistics per workflow.
    """
    org_id = current_user.get("org_id")
    org_oid = ObjectId(org_id)

    # Aggregate stats per workflow
    pipeline = [
        {"$match": {"org_id": org_oid}},
        {"$group": {
            "_id": "$workflow_id",
            "total": {"$sum": 1},
            "successful": {"$sum": {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}},
            "failed": {"$sum": {"$cond": [{"$eq": ["$status", "failed"]}, 1, 0]}},
            "avg_duration": {"$avg": "$duration_ms"},
            "last_execution": {"$max": "$started_at"}
        }},
        {"$sort": {"total": -1}},
        {"$limit": limit}
    ]

    results = await db.workflow_executions.aggregate(pipeline).to_list(limit)

    # Get workflow names
    workflow_ids = [r["_id"] for r in results]
    workflows = {}
    async for w in db.workflows.find({"_id": {"$in": workflow_ids}}, {"name": 1}):
        workflows[w["_id"]] = w["name"]

    stats = []
    for r in results:
        workflow_id = r["_id"]
        total = r["total"]
        successful = r["successful"]
        success_rate = (successful / total * 100) if total > 0 else 0

        stats.append(WorkflowStats(
            workflow_id=str(workflow_id),
            workflow_name=workflows.get(workflow_id, "Unknown"),
            total_executions=total,
            successful_executions=successful,
            failed_executions=r["failed"],
            success_rate=round(success_rate, 2),
            avg_duration_ms=round(r["avg_duration"] or 0, 2),
            last_execution=r["last_execution"].isoformat() if r["last_execution"] else None
        ))

    return stats


@router.get("/executions", response_model=List[RecentExecution])
async def get_recent_executions(
    limit: int = Query(default=20, ge=1, le=100),
    status_filter: Optional[str] = Query(default=None, description="Filter by status: completed, failed"),
    workflow_id: Optional[str] = Query(default=None, description="Filter by workflow ID"),
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get recent workflow executions.
    """
    org_id = current_user.get("org_id")
    org_oid = ObjectId(org_id)

    # Build query
    query = {"org_id": org_oid}
    if status_filter:
        query["status"] = status_filter
    if workflow_id:
        try:
            query["workflow_id"] = ObjectId(workflow_id)
        except:
            pass

    # Get executions
    cursor = db.workflow_executions.find(query).sort("started_at", -1).limit(limit)

    # Get workflow names
    executions_list = await cursor.to_list(limit)
    workflow_ids = list(set(e["workflow_id"] for e in executions_list))
    workflows = {}
    async for w in db.workflows.find({"_id": {"$in": workflow_ids}}, {"name": 1}):
        workflows[w["_id"]] = w["name"]

    results = []
    for e in executions_list:
        results.append(RecentExecution(
            execution_id=str(e["_id"]),
            workflow_id=str(e["workflow_id"]),
            workflow_name=workflows.get(e["workflow_id"], "Unknown"),
            status=e["status"],
            duration_ms=e.get("duration_ms", 0),
            steps_count=len(e.get("steps", [])),
            error=e.get("error"),
            started_at=e["started_at"].isoformat() if hasattr(e["started_at"], "isoformat") else str(e["started_at"]),
            completed_at=e["completed_at"].isoformat() if hasattr(e["completed_at"], "isoformat") else str(e["completed_at"])
        ))

    return results


@router.get("/errors", response_model=List[ErrorLog])
async def get_error_logs(
    limit: int = Query(default=20, ge=1, le=100),
    workflow_id: Optional[str] = Query(default=None),
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get recent error logs from workflow executions.
    """
    org_id = current_user.get("org_id")
    org_oid = ObjectId(org_id)

    # Build query for failed executions
    query = {"org_id": org_oid, "status": "failed"}
    if workflow_id:
        try:
            query["workflow_id"] = ObjectId(workflow_id)
        except:
            pass

    # Get failed executions
    cursor = db.workflow_executions.find(query).sort("started_at", -1).limit(limit)
    executions = await cursor.to_list(limit)

    # Get workflow names
    workflow_ids = list(set(e["workflow_id"] for e in executions))
    workflows = {}
    async for w in db.workflows.find({"_id": {"$in": workflow_ids}}, {"name": 1}):
        workflows[w["_id"]] = w["name"]

    errors = []
    for e in executions:
        # Check for execution-level error
        if e.get("error"):
            errors.append(ErrorLog(
                execution_id=str(e["_id"]),
                workflow_id=str(e["workflow_id"]),
                workflow_name=workflows.get(e["workflow_id"], "Unknown"),
                node_id=None,
                node_type=None,
                error_message=e["error"],
                timestamp=e["started_at"].isoformat() if hasattr(e["started_at"], "isoformat") else str(e["started_at"])
            ))

        # Check for step-level errors
        for step in e.get("steps", []):
            if step.get("status") == "error" and step.get("error"):
                errors.append(ErrorLog(
                    execution_id=str(e["_id"]),
                    workflow_id=str(e["workflow_id"]),
                    workflow_name=workflows.get(e["workflow_id"], "Unknown"),
                    node_id=step.get("node_id"),
                    node_type=step.get("node_type"),
                    error_message=step["error"],
                    timestamp=e["started_at"].isoformat() if hasattr(e["started_at"], "isoformat") else str(e["started_at"])
                ))

    return errors[:limit]


@router.get("/trends", response_model=List[ExecutionTrend])
async def get_execution_trends(
    days: int = Query(default=7, ge=1, le=30),
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get execution trends over the past N days.
    """
    org_id = current_user.get("org_id")
    org_oid = ObjectId(org_id)

    now = datetime.utcnow()
    start_date = (now - timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)

    # Aggregate by date
    pipeline = [
        {"$match": {
            "org_id": org_oid,
            "started_at": {"$gte": start_date}
        }},
        {"$group": {
            "_id": {
                "$dateToString": {
                    "format": "%Y-%m-%d",
                    "date": "$started_at"
                }
            },
            "total": {"$sum": 1},
            "successful": {"$sum": {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}},
            "failed": {"$sum": {"$cond": [{"$eq": ["$status", "failed"]}, 1, 0]}}
        }},
        {"$sort": {"_id": 1}}
    ]

    results = await db.workflow_executions.aggregate(pipeline).to_list(days)

    # Fill in missing dates
    trends = []
    current = start_date
    result_map = {r["_id"]: r for r in results}

    while current <= now:
        date_str = current.strftime("%Y-%m-%d")
        if date_str in result_map:
            r = result_map[date_str]
            trends.append(ExecutionTrend(
                date=date_str,
                total=r["total"],
                successful=r["successful"],
                failed=r["failed"]
            ))
        else:
            trends.append(ExecutionTrend(
                date=date_str,
                total=0,
                successful=0,
                failed=0
            ))
        current += timedelta(days=1)

    return trends


@router.get("/node-stats", response_model=List[NodeTypeStats])
async def get_node_type_stats(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get execution statistics by node type.
    """
    org_id = current_user.get("org_id")
    org_oid = ObjectId(org_id)

    # Aggregate stats from steps
    pipeline = [
        {"$match": {"org_id": org_oid}},
        {"$unwind": "$steps"},
        {"$group": {
            "_id": "$steps.node_type",
            "total": {"$sum": 1},
            "successful": {"$sum": {"$cond": [{"$eq": ["$steps.status", "success"]}, 1, 0]}},
            "failed": {"$sum": {"$cond": [{"$eq": ["$steps.status", "error"]}, 1, 0]}},
            "avg_duration": {"$avg": "$steps.duration_ms"}
        }},
        {"$sort": {"total": -1}}
    ]

    results = await db.workflow_executions.aggregate(pipeline).to_list(20)

    stats = []
    for r in results:
        if r["_id"]:  # Skip null node types
            stats.append(NodeTypeStats(
                node_type=r["_id"],
                total_executions=r["total"],
                successful=r["successful"],
                failed=r["failed"],
                avg_duration_ms=round(r["avg_duration"] or 0, 2)
            ))

    return stats
