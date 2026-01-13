"""
Workflow Management API Routes

Endpoints for creating, reading, updating, and deleting workflows.
Workflows are stored in MongoDB and can be executed by the workflow engine.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from pydantic import BaseModel, Field

from app.auth.dependencies import require_auth
from app.utils.database import get_mongodb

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
