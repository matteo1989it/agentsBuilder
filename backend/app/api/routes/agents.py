"""
Agent management API endpoints.

CRUD operations for agents:
- GET /api/agents: List accessible agents
- POST /api/agents: Create new agent (admin only)
- GET /api/agents/{id}: Get agent details
- PUT /api/agents/{id}: Update agent (admin only)
- DELETE /api/agents/{id}: Delete agent (admin only)
"""
import logging
from datetime import datetime
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.models.agent import Agent, AgentCreate, AgentUpdate
from app.auth.dependencies import require_auth, require_admin
from app.utils.database import get_mongodb

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agents", tags=["agents"])


def serialize_agent(agent: Dict[str, Any]) -> Dict[str, Any]:
    """Convert ObjectId fields to strings for JSON serialization."""
    agent["_id"] = str(agent["_id"])
    agent["org_id"] = str(agent["org_id"])
    agent["created_by"] = str(agent["created_by"])
    if "document_ids" in agent:
        agent["document_ids"] = [str(doc_id) for doc_id in agent["document_ids"]]
    # Legacy workflow steps
    if "workflow" in agent:
        for step in agent["workflow"]:
            if "agent_id" in step:
                step["agent_id"] = str(step["agent_id"])
    # New workflow_config - serialize agent IDs in pattern configs
    if "workflow_config" in agent and agent["workflow_config"]:
        wf_config = agent["workflow_config"]
        # Chain pattern
        if wf_config.get("chain") and wf_config["chain"].get("sequence"):
            wf_config["chain"]["sequence"] = [str(aid) for aid in wf_config["chain"]["sequence"]]
        # Parallel pattern
        if wf_config.get("parallel"):
            if wf_config["parallel"].get("fan_out"):
                wf_config["parallel"]["fan_out"] = [str(aid) for aid in wf_config["parallel"]["fan_out"]]
            if wf_config["parallel"].get("fan_in"):
                wf_config["parallel"]["fan_in"] = str(wf_config["parallel"]["fan_in"])
        # Router pattern
        if wf_config.get("router") and wf_config["router"].get("agents"):
            wf_config["router"]["agents"] = [str(aid) for aid in wf_config["router"]["agents"]]
        # Orchestrator pattern
        if wf_config.get("orchestrator") and wf_config["orchestrator"].get("agents"):
            wf_config["orchestrator"]["agents"] = [str(aid) for aid in wf_config["orchestrator"]["agents"]]
        # Evaluator-Optimizer pattern
        if wf_config.get("evaluator_optimizer"):
            if wf_config["evaluator_optimizer"].get("generator"):
                wf_config["evaluator_optimizer"]["generator"] = str(wf_config["evaluator_optimizer"]["generator"])
            if wf_config["evaluator_optimizer"].get("evaluator"):
                wf_config["evaluator_optimizer"]["evaluator"] = str(wf_config["evaluator_optimizer"]["evaluator"])
        # Agents-as-Tools pattern
        if wf_config.get("agents_as_tools") and wf_config["agents_as_tools"].get("child_agents"):
            wf_config["agents_as_tools"]["child_agents"] = [str(aid) for aid in wf_config["agents_as_tools"]["child_agents"]]
    return agent


@router.get("", response_model=List[Agent])
async def list_agents(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    List all agents accessible by the current user.

    Admin users see all agents in their organization.
    Regular users see only agents they have access to.

    Args:
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        List of accessible agents
    """
    org_id = ObjectId(current_user["org_id"])

    if current_user["role"] == "admin":
        # Admins see all agents in their org
        query = {"org_id": org_id}
    else:
        # Regular users see only assigned agents
        agent_ids = [ObjectId(aid) for aid in current_user.get("agent_access", [])]
        query = {"_id": {"$in": agent_ids}, "org_id": org_id}

    agents = await db.agents.find(query).to_list(length=100)
    return [serialize_agent(agent) for agent in agents]


@router.post("", response_model=Agent, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_data: AgentCreate,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Create a new agent (admin only).

    Args:
        agent_data: Agent creation data
        current_user: Authenticated admin user
        db: MongoDB database

    Returns:
        Created agent document
    """
    # Ensure agent belongs to user's organization
    if agent_data.org_id != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot create agent for different organization"
        )

    agent_dict = agent_data.model_dump(by_alias=True)
    agent_dict["org_id"] = ObjectId(agent_data.org_id)
    agent_dict["created_at"] = datetime.utcnow()
    agent_dict["created_by"] = ObjectId(current_user["_id"])
    agent_dict["document_ids"] = []

    result = await db.agents.insert_one(agent_dict)

    # Fetch created agent
    created_agent = await db.agents.find_one({"_id": result.inserted_id})

    logger.info(f"Agent created: {created_agent['name']} by {current_user['email']}")
    return serialize_agent(created_agent)


@router.get("/{agent_id}", response_model=Agent)
async def get_agent(
    agent_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get agent details.

    Args:
        agent_id: Agent ID
        current_user: Authenticated user
        db: MongoDB database

    Returns:
        Agent document

    Raises:
        HTTPException: If agent not found or user doesn't have access
    """
    try:
        agent_oid = ObjectId(agent_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid agent ID format"
        )

    agent = await db.agents.find_one({"_id": agent_oid})

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )

    # Check access
    if current_user["role"] != "admin":
        if agent_id not in current_user.get("agent_access", []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this agent"
            )

    # Ensure agent belongs to user's org
    if str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this agent"
        )

    return serialize_agent(agent)


@router.put("/{agent_id}", response_model=Agent)
async def update_agent(
    agent_id: str,
    agent_update: AgentUpdate,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update an agent (admin only).

    Args:
        agent_id: Agent ID
        agent_update: Agent fields to update
        current_user: Authenticated admin user
        db: MongoDB database

    Returns:
        Updated agent document
    """
    try:
        agent_oid = ObjectId(agent_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid agent ID format"
        )

    # Check agent exists and belongs to user's org
    agent = await db.agents.find_one({"_id": agent_oid})
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )

    if str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot update agent from different organization"
        )

    # Update agent
    update_data = agent_update.model_dump(exclude_unset=True, by_alias=True)
    if not update_data:
        return serialize_agent(agent)

    await db.agents.update_one(
        {"_id": agent_oid},
        {"$set": update_data}
    )

    # Fetch updated agent
    updated_agent = await db.agents.find_one({"_id": agent_oid})

    logger.info(f"Agent updated: {updated_agent['name']} by {current_user['email']}")
    return serialize_agent(updated_agent)


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: str,
    current_user: Dict[str, Any] = Depends(require_admin),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Delete an agent (admin only).

    Args:
        agent_id: Agent ID
        current_user: Authenticated admin user
        db: MongoDB database
    """
    try:
        agent_oid = ObjectId(agent_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid agent ID format"
        )

    # Check agent exists and belongs to user's org
    agent = await db.agents.find_one({"_id": agent_oid})
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )

    if str(agent["org_id"]) != current_user["org_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete agent from different organization"
        )

    # Delete agent
    await db.agents.delete_one({"_id": agent_oid})

    # Remove agent from user access lists
    await db.users.update_many(
        {"agent_access": agent_id},
        {"$pull": {"agent_access": agent_id}}
    )

    logger.info(f"Agent deleted: {agent['name']} by {current_user['email']}")
