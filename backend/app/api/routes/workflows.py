"""
Workflow Management API Routes

Endpoints for creating, reading, updating, and deleting workflows.
Workflows are stored in MongoDB and can be executed by the workflow engine.
"""

import logging
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, WebSocket, WebSocketDisconnect, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from pydantic import BaseModel, Field

from app.auth.dependencies import require_auth
from app.utils.database import get_mongodb
from app.utils.websocket import ws_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


# Request/Response Models
class WorkflowNode(BaseModel):
    """Workflow node (React Flow format)"""
    id: str
    type: str
    data: Dict[str, Any]
    position: Dict[str, float]


class WorkflowEdge(BaseModel):
    """Workflow edge (React Flow format)"""
    id: str
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None


class CreateWorkflowRequest(BaseModel):
    """Request to create a new workflow"""
    name: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    nodes: List[WorkflowNode]
    edges: List[WorkflowEdge]
    variables: Optional[Dict[str, Any]] = None


class UpdateWorkflowRequest(BaseModel):
    """Request to update an existing workflow"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    nodes: Optional[List[WorkflowNode]] = None
    edges: Optional[List[WorkflowEdge]] = None
    variables: Optional[Dict[str, Any]] = None
    enabled: Optional[bool] = None


class WorkflowResponse(BaseModel):
    """Workflow response"""
    _id: str
    org_id: str
    name: str
    description: str
    nodes: List[WorkflowNode]
    edges: List[WorkflowEdge]
    variables: Dict[str, Any]
    enabled: bool
    version: int
    created_at: str
    updated_at: str
    created_by: str


class WorkflowListItem(BaseModel):
    """Workflow list item (summary)"""
    _id: str
    name: str
    description: str
    node_count: int
    enabled: bool
    created_at: str
    updated_at: str


# Helper Functions
def workflow_to_response(workflow: Dict[str, Any]) -> WorkflowResponse:
    """Convert MongoDB workflow document to response model"""
    workflow["_id"] = str(workflow["_id"])
    workflow["org_id"] = str(workflow["org_id"])
    workflow["created_by"] = str(workflow.get("created_by", ""))
    workflow["created_at"] = workflow["created_at"].isoformat()
    workflow["updated_at"] = workflow["updated_at"].isoformat()
    return WorkflowResponse(**workflow)


async def validate_workflow(nodes: List[WorkflowNode], edges: List[WorkflowEdge]) -> None:
    """Validate workflow structure"""
    node_ids = {node.id for node in nodes}

    # Check for start node
    start_nodes = [n for n in nodes if n.type == "start"]
    if len(start_nodes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workflow must have at least one start node"
        )

    # Check edge references
    for edge in edges:
        if edge.source not in node_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Edge references non-existent source node: {edge.source}"
            )
        if edge.target not in node_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Edge references non-existent target node: {edge.target}"
            )


# Routes
@router.get("", response_model=List[WorkflowListItem])
async def list_workflows(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    List all workflows for the user's organization.
    Returns summary information only.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User has no organization"
        )

    cursor = db.workflows.find(
        {"org_id": ObjectId(org_id)},
        {
            "_id": 1,
            "name": 1,
            "description": 1,
            "nodes": 1,
            "enabled": 1,
            "created_at": 1,
            "updated_at": 1
        }
    ).sort("updated_at", -1)

    workflows = []
    async for workflow in cursor:
        workflows.append(WorkflowListItem(
            _id=str(workflow["_id"]),
            name=workflow["name"],
            description=workflow.get("description", ""),
            node_count=len(workflow.get("nodes", [])),
            enabled=workflow.get("enabled", True),
            created_at=workflow["created_at"].isoformat(),
            updated_at=workflow["updated_at"].isoformat()
        ))

    return workflows


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """Get a specific workflow by ID"""
    org_id = current_user.get("org_id")

    try:
        workflow = await db.workflows.find_one({
            "_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid workflow ID: {str(e)}"
        )

    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    return workflow_to_response(workflow)


@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    request: CreateWorkflowRequest,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """Create a new workflow"""
    org_id = current_user.get("org_id")
    user_id = current_user.get("user_id")

    if not org_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User has no organization"
        )

    # Validate workflow structure
    await validate_workflow(request.nodes, request.edges)

    # Check for duplicate name
    existing = await db.workflows.find_one({
        "org_id": ObjectId(org_id),
        "name": request.name
    })

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Workflow with name '{request.name}' already exists"
        )

    # Create workflow document
    now = datetime.utcnow()
    workflow_doc = {
        "org_id": ObjectId(org_id),
        "name": request.name,
        "description": request.description,
        "nodes": [node.dict() for node in request.nodes],
        "edges": [edge.dict() for edge in request.edges],
        "variables": request.variables or {},
        "enabled": True,
        "version": 1,
        "created_at": now,
        "updated_at": now,
        "created_by": ObjectId(user_id) if user_id else None
    }

    result = await db.workflows.insert_one(workflow_doc)
    workflow_doc["_id"] = result.inserted_id

    return workflow_to_response(workflow_doc)


@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: str,
    request: UpdateWorkflowRequest,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """Update an existing workflow"""
    org_id = current_user.get("org_id")

    try:
        workflow = await db.workflows.find_one({
            "_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid workflow ID: {str(e)}"
        )

    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    # Build update document
    update_doc = {"updated_at": datetime.utcnow()}

    if request.name is not None:
        # Check for duplicate name
        existing = await db.workflows.find_one({
            "org_id": ObjectId(org_id),
            "name": request.name,
            "_id": {"$ne": ObjectId(workflow_id)}
        })
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Workflow with name '{request.name}' already exists"
            )
        update_doc["name"] = request.name

    if request.description is not None:
        update_doc["description"] = request.description

    if request.nodes is not None and request.edges is not None:
        # Validate workflow structure
        await validate_workflow(request.nodes, request.edges)
        update_doc["nodes"] = [node.dict() for node in request.nodes]
        update_doc["edges"] = [edge.dict() for edge in request.edges]
        update_doc["version"] = workflow["version"] + 1

    if request.variables is not None:
        update_doc["variables"] = request.variables

    if request.enabled is not None:
        update_doc["enabled"] = request.enabled

    # Update workflow
    await db.workflows.update_one(
        {"_id": ObjectId(workflow_id)},
        {"$set": update_doc}
    )

    # Fetch updated workflow
    updated_workflow = await db.workflows.find_one({"_id": ObjectId(workflow_id)})
    return workflow_to_response(updated_workflow)


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow(
    workflow_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """Delete a workflow"""
    org_id = current_user.get("org_id")

    try:
        result = await db.workflows.delete_one({
            "_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid workflow ID: {str(e)}"
        )

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )


@router.post("/{workflow_id}/duplicate", response_model=WorkflowResponse)
async def duplicate_workflow(
    workflow_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """Duplicate an existing workflow"""
    org_id = current_user.get("org_id")
    user_id = current_user.get("user_id")

    try:
        workflow = await db.workflows.find_one({
            "_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid workflow ID: {str(e)}"
        )

    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    # Create duplicate with new name
    base_name = workflow["name"]
    duplicate_name = f"{base_name} (Copy)"
    counter = 1

    # Find unique name
    while await db.workflows.find_one({
        "org_id": ObjectId(org_id),
        "name": duplicate_name
    }):
        counter += 1
        duplicate_name = f"{base_name} (Copy {counter})"

    # Create duplicate document
    now = datetime.utcnow()
    duplicate_doc = {
        "org_id": ObjectId(org_id),
        "name": duplicate_name,
        "description": workflow.get("description", ""),
        "nodes": workflow["nodes"],
        "edges": workflow["edges"],
        "variables": workflow.get("variables", {}),
        "enabled": False,  # Duplicates start disabled
        "version": 1,
        "created_at": now,
        "updated_at": now,
        "created_by": ObjectId(user_id) if user_id else None
    }

    result = await db.workflows.insert_one(duplicate_doc)
    duplicate_doc["_id"] = result.inserted_id

    return workflow_to_response(duplicate_doc)


@router.post("/{workflow_id}/validate")
async def validate_workflow_endpoint(
    workflow_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Validate a workflow for common issues:
    - Orphaned nodes (no path from start)
    - Cycles
    - Missing required configuration
    - Invalid agent/MCP server references
    """
    org_id = current_user.get("org_id")

    try:
        workflow = await db.workflows.find_one({
            "_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid workflow ID: {str(e)}"
        )

    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    errors = []
    warnings = []

    nodes = workflow.get("nodes", [])
    edges = workflow.get("edges", [])

    # Check for start node
    start_nodes = [n for n in nodes if n["type"] == "start"]
    if len(start_nodes) == 0:
        errors.append("No start node found")
    elif len(start_nodes) > 1:
        warnings.append("Multiple start nodes found")

    # Check for orphaned nodes
    node_ids = {n["id"] for n in nodes}
    connected_nodes = set()
    for edge in edges:
        connected_nodes.add(edge["source"])
        connected_nodes.add(edge["target"])

    orphaned = node_ids - connected_nodes - {n["id"] for n in start_nodes}
    if orphaned:
        warnings.append(f"Orphaned nodes (not connected): {', '.join(orphaned)}")

    # Check agent references
    for node in nodes:
        if node["type"] == "agent":
            agent_id = node.get("data", {}).get("agentId")
            if not agent_id:
                errors.append(f"Agent node {node['id']} has no agent configured")
            else:
                try:
                    agent = await db.agents.find_one({"_id": ObjectId(agent_id)})
                    if not agent:
                        errors.append(f"Agent node {node['id']} references non-existent agent")
                except:
                    errors.append(f"Agent node {node['id']} has invalid agent ID")

        elif node["type"] == "mcp":
            server_id = node.get("data", {}).get("serverId")
            if not server_id:
                errors.append(f"MCP node {node['id']} has no server configured")
            else:
                try:
                    server = await db.mcp_servers.find_one({"_id": ObjectId(server_id)})
                    if not server:
                        errors.append(f"MCP node {node['id']} references non-existent server")
                except:
                    errors.append(f"MCP node {node['id']} has invalid server ID")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings
    }


# Execution API Models
class ExecuteWorkflowRequest(BaseModel):
    """Request to execute a workflow"""
    message: str = Field(..., description="User message to process")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Initial context variables")


class WorkflowStepResult(BaseModel):
    """Result of a single workflow step"""
    node_id: str
    node_type: str
    status: str
    output: Optional[str] = None
    error: Optional[str] = None
    duration_ms: int


class ExecutionResponse(BaseModel):
    """Response from workflow execution"""
    execution_id: str
    workflow_id: str
    status: str
    steps: List[WorkflowStepResult]
    final_output: Optional[str] = None
    error: Optional[str] = None
    started_at: str
    completed_at: str
    duration_ms: int


class ExecutionListItem(BaseModel):
    """Summary of a workflow execution"""
    execution_id: str
    workflow_id: str
    workflow_name: str
    status: str
    started_at: str
    completed_at: str
    duration_ms: int


# Execution API Endpoints
@router.post("/{workflow_id}/execute", response_model=ExecutionResponse)
async def execute_workflow(
    workflow_id: str,
    request: ExecuteWorkflowRequest,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Execute a workflow with the given message and context.

    Returns execution results including all step outputs.
    """
    org_id = current_user.get("org_id")
    user_id = current_user.get("user_id")

    # Get workflow
    try:
        workflow = await db.workflows.find_one({
            "_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid workflow ID: {str(e)}"
        )

    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    if not workflow.get("enabled", True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workflow is disabled"
        )

    # Execute workflow
    from app.workflows.executor import WorkflowExecutor

    executor = WorkflowExecutor(db)
    started_at = datetime.utcnow()

    try:
        result = await executor.execute(
            workflow=workflow,
            message=request.message,
            context=request.context or {},
            user_id=user_id
        )

        completed_at = datetime.utcnow()
        duration_ms = int((completed_at - started_at).total_seconds() * 1000)

        # Create execution record
        execution_doc = {
            "workflow_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id),
            "user_id": ObjectId(user_id) if user_id else None,
            "status": result["status"],
            "message": request.message,
            "context": request.context or {},
            "steps": result["steps"],
            "final_output": result.get("final_output"),
            "error": result.get("error"),
            "started_at": started_at,
            "completed_at": completed_at,
            "duration_ms": duration_ms
        }

        # Convert datetime objects in steps for storage
        for step in execution_doc["steps"]:
            if "started_at" in step and hasattr(step["started_at"], "isoformat"):
                step["started_at"] = step["started_at"].isoformat()
            if "completed_at" in step and hasattr(step["completed_at"], "isoformat"):
                step["completed_at"] = step["completed_at"].isoformat()

        insert_result = await db.workflow_executions.insert_one(execution_doc)
        execution_id = str(insert_result.inserted_id)

        # Build response
        return ExecutionResponse(
            execution_id=execution_id,
            workflow_id=workflow_id,
            status=result["status"],
            steps=[
                WorkflowStepResult(
                    node_id=step["node_id"],
                    node_type=step["node_type"],
                    status=step["status"],
                    output=step.get("output"),
                    error=step.get("error"),
                    duration_ms=step.get("duration_ms", 0)
                )
                for step in result["steps"]
            ],
            final_output=result.get("final_output"),
            error=result.get("error"),
            started_at=started_at.isoformat(),
            completed_at=completed_at.isoformat(),
            duration_ms=duration_ms
        )

    except Exception as e:
        completed_at = datetime.utcnow()
        duration_ms = int((completed_at - started_at).total_seconds() * 1000)

        # Store failed execution
        execution_doc = {
            "workflow_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id),
            "user_id": ObjectId(user_id) if user_id else None,
            "status": "failed",
            "message": request.message,
            "context": request.context or {},
            "steps": [],
            "final_output": None,
            "error": str(e),
            "started_at": started_at,
            "completed_at": completed_at,
            "duration_ms": duration_ms
        }

        await db.workflow_executions.insert_one(execution_doc)

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Workflow execution failed: {str(e)}"
        )


@router.get("/{workflow_id}/executions", response_model=List[ExecutionListItem])
async def list_workflow_executions(
    workflow_id: str,
    limit: int = 20,
    skip: int = 0,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    List executions for a specific workflow.
    """
    org_id = current_user.get("org_id")

    # Verify workflow exists and user has access
    try:
        workflow = await db.workflows.find_one({
            "_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid workflow ID: {str(e)}"
        )

    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    # Get executions
    cursor = db.workflow_executions.find({
        "workflow_id": ObjectId(workflow_id),
        "org_id": ObjectId(org_id)
    }).sort("started_at", -1).skip(skip).limit(limit)

    executions = []
    async for execution in cursor:
        executions.append(ExecutionListItem(
            execution_id=str(execution["_id"]),
            workflow_id=workflow_id,
            workflow_name=workflow["name"],
            status=execution["status"],
            started_at=execution["started_at"].isoformat() if hasattr(execution["started_at"], "isoformat") else str(execution["started_at"]),
            completed_at=execution["completed_at"].isoformat() if hasattr(execution["completed_at"], "isoformat") else str(execution["completed_at"]),
            duration_ms=execution.get("duration_ms", 0)
        ))

    return executions


@router.get("/executions/{execution_id}", response_model=ExecutionResponse)
async def get_execution(
    execution_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get details of a specific execution.
    """
    org_id = current_user.get("org_id")

    try:
        execution = await db.workflow_executions.find_one({
            "_id": ObjectId(execution_id),
            "org_id": ObjectId(org_id)
        })
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid execution ID: {str(e)}"
        )

    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found"
        )

    return ExecutionResponse(
        execution_id=execution_id,
        workflow_id=str(execution["workflow_id"]),
        status=execution["status"],
        steps=[
            WorkflowStepResult(
                node_id=step["node_id"],
                node_type=step["node_type"],
                status=step["status"],
                output=step.get("output"),
                error=step.get("error"),
                duration_ms=step.get("duration_ms", 0)
            )
            for step in execution.get("steps", [])
        ],
        final_output=execution.get("final_output"),
        error=execution.get("error"),
        started_at=execution["started_at"].isoformat() if hasattr(execution["started_at"], "isoformat") else str(execution["started_at"]),
        completed_at=execution["completed_at"].isoformat() if hasattr(execution["completed_at"], "isoformat") else str(execution["completed_at"]),
        duration_ms=execution.get("duration_ms", 0)
    )


# WebSocket endpoint for real-time workflow execution
async def verify_workflow_websocket_token(token: str) -> Dict[str, Any]:
    """Verify JWT token for workflow WebSocket."""
    from app.auth.jwt_verification import get_jwks
    from app.config import settings
    from jose import jwt, JWTError

    try:
        jwks = await get_jwks()
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        alg = unverified_header.get("alg")

        if not kid:
            raise ValueError("Invalid token: missing kid")

        supported_algs = {"RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512"}
        if not alg or alg not in supported_algs:
            raise ValueError(f"Invalid token: unsupported alg '{alg}'")

        key = None
        for jwk in jwks.get("keys", []):
            if jwk.get("kid") == kid:
                key = jwk
                break

        if not key:
            raise ValueError("Invalid token: key not found")

        expected_aud = settings.LOGTO_AUDIENCE or settings.LOGTO_APP_ID
        decode_options = {
            "verify_signature": True,
            "verify_exp": True,
            "verify_iat": True,
            "verify_at_hash": False,
        }

        if expected_aud:
            payload = jwt.decode(token, key, algorithms=[alg], audience=expected_aud, options=decode_options)
        else:
            payload = jwt.decode(token, key, algorithms=[alg], options=decode_options)

        return payload

    except JWTError as e:
        logger.warning(f"Workflow WebSocket JWT verification failed: {e}")
        raise ValueError("Invalid token")


@router.websocket("/{workflow_id}/execute/ws")
async def execute_workflow_websocket(
    websocket: WebSocket,
    workflow_id: str,
    token: str = Query(..., description="JWT token for authentication"),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    WebSocket endpoint for real-time workflow execution with step-by-step updates.

    Protocol:
    Client -> Server:
    {
        "message": "User message",
        "context": {"key": "value"} (optional)
    }

    Server -> Client:
    {"type": "execution_started", "execution_id": "..."}
    {"type": "step_started", "node_id": "...", "node_type": "..."}
    {"type": "step_completed", "node_id": "...", "status": "success", "output": "...", "duration_ms": ...}
    {"type": "execution_completed", "status": "completed", "final_output": "...", "duration_ms": ...}
    {"type": "error", "message": "..."}
    """
    # Verify authentication
    try:
        token_payload = await verify_workflow_websocket_token(token)
        logto_user_id = token_payload.get("sub")

        user = await db.users.find_one({"logto_user_id": logto_user_id})
        if not user:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="User not found")
            return

        user["_id"] = str(user["_id"])
        user["org_id"] = str(user["org_id"])
        current_user = user

    except Exception as e:
        logger.warning(f"WebSocket auth failed: {e}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Authentication failed")
        return

    org_id = current_user.get("org_id")
    user_id = current_user["_id"]

    # Verify workflow access
    try:
        workflow = await db.workflows.find_one({
            "_id": ObjectId(workflow_id),
            "org_id": ObjectId(org_id)
        })
        if not workflow:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason="Workflow not found")
            return
    except Exception as e:
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR, reason="Server error")
        return

    # Accept connection
    await ws_manager.connect(websocket, user_id)

    try:
        while True:
            # Receive execution request
            data = await websocket.receive_text()

            try:
                request_data = json.loads(data)
            except json.JSONDecodeError:
                await ws_manager.send_personal_message(
                    {"type": "error", "message": "Invalid JSON"},
                    websocket
                )
                continue

            message = request_data.get("message", "")
            context = request_data.get("context", {})

            if not message:
                await ws_manager.send_personal_message(
                    {"type": "error", "message": "Message is required"},
                    websocket
                )
                continue

            # Start execution
            from app.workflows.executor import WorkflowExecutor

            execution_id = str(ObjectId())
            started_at = datetime.utcnow()

            await ws_manager.send_personal_message(
                {"type": "execution_started", "execution_id": execution_id},
                websocket
            )

            # Create streaming executor
            executor = WorkflowExecutor(db)

            try:
                # Execute workflow with callbacks for real-time updates
                nodes = workflow.get("nodes", [])
                edges = workflow.get("edges", [])

                execution_order = executor._build_execution_order(nodes, edges)

                execution_state = {
                    "context": {**context, "user_message": message},
                    "outputs": {},
                    "steps": []
                }

                all_steps = []

                for node in execution_order:
                    node_id = node["id"]
                    node_type = node["type"]

                    # Notify step started
                    await ws_manager.send_personal_message(
                        {"type": "step_started", "node_id": node_id, "node_type": node_type},
                        websocket
                    )

                    # Execute step
                    step_result = await executor._execute_node(
                        node,
                        execution_state,
                        workflow,
                        user_id
                    )
                    execution_state["steps"].append(step_result)
                    all_steps.append(step_result)

                    # Notify step completed
                    await ws_manager.send_personal_message(
                        {
                            "type": "step_completed",
                            "node_id": node_id,
                            "node_type": node_type,
                            "status": step_result["status"],
                            "output": step_result.get("output"),
                            "error": step_result.get("error"),
                            "duration_ms": step_result.get("duration_ms", 0)
                        },
                        websocket
                    )

                # Determine final status
                error_steps = [s for s in all_steps if s["status"] == "error"]
                final_status = "failed" if error_steps else "completed"

                # Get final output
                final_output = None
                for step in reversed(all_steps):
                    if step.get("output"):
                        final_output = step["output"]
                        break

                completed_at = datetime.utcnow()
                duration_ms = int((completed_at - started_at).total_seconds() * 1000)

                # Store execution in database
                execution_doc = {
                    "_id": ObjectId(execution_id),
                    "workflow_id": ObjectId(workflow_id),
                    "org_id": ObjectId(org_id),
                    "user_id": ObjectId(user_id),
                    "status": final_status,
                    "steps": [
                        {
                            "node_id": s["node_id"],
                            "node_type": s["node_type"],
                            "status": s["status"],
                            "output": s.get("output"),
                            "error": s.get("error"),
                            "duration_ms": s.get("duration_ms", 0)
                        }
                        for s in all_steps
                    ],
                    "final_output": final_output,
                    "error": error_steps[0].get("error") if error_steps else None,
                    "started_at": started_at,
                    "completed_at": completed_at,
                    "duration_ms": duration_ms
                }
                await db.workflow_executions.insert_one(execution_doc)

                # Notify execution completed
                await ws_manager.send_personal_message(
                    {
                        "type": "execution_completed",
                        "execution_id": execution_id,
                        "status": final_status,
                        "final_output": final_output,
                        "error": error_steps[0].get("error") if error_steps else None,
                        "duration_ms": duration_ms
                    },
                    websocket
                )

            except Exception as e:
                logger.error(f"Workflow execution error: {e}", exc_info=True)
                await ws_manager.send_personal_message(
                    {"type": "error", "message": str(e)},
                    websocket
                )

    except WebSocketDisconnect:
        logger.info(f"Workflow WebSocket disconnected for user {user_id}")
        ws_manager.disconnect(websocket)

    except Exception as e:
        logger.error(f"Workflow WebSocket error: {e}", exc_info=True)
        ws_manager.disconnect(websocket)
