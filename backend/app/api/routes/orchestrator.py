"""
API routes for the workflow orchestrator agent.

Provides endpoints for AI-powered workflow creation,
template management, and workflow manipulation.
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from uuid import UUID
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.agents.orchestrator import (
    WorkflowOrchestratorAgent, WorkflowGenerationMode, 
    WorkflowGenerationRequest, WorkflowTemplate, WorkflowUpdate,
    WorkflowManipulationAction
)
from app.auth.dependencies import get_current_user
from app.models.user import User
from app.models.workflow_template import (
    WorkflowTemplateCreate, WorkflowTemplateUpdate, WorkflowTemplate
)
from app.crud.workflow_template import workflow_template_crud
from app.utils.database import get_mongodb

router = APIRouter(prefix="/api/orchestrator", tags=["orchestrator"])


class WorkflowGenerationResponse(BaseModel):
    """Response model for workflow generation."""
    workflow_id: str
    name: str
    description: str
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    metadata: Dict[str, Any]


class WorkflowManipulationResponse(BaseModel):
    """Response model for workflow manipulation."""
    success: bool
    message: str
    modified_nodes: Optional[List[Dict[str, Any]]] = None
    modified_edges: Optional[List[Dict[str, Any]]] = None


@router.post("/generate", response_model=WorkflowGenerationResponse)
async def generate_workflow(
    request: WorkflowGenerationRequest,
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
    current_user: User = Depends(get_current_user)
):
    """
    Generate a workflow using AI.
    
    Args:
        request: Workflow generation request
        db: MongoDB database
        current_user: Current authenticated user
        
    Returns:
        Generated workflow
    """
    from app.nodes.factory import create_node
    
    # Create orchestrator agent instance
    orchestrator_config = {
        "model": "gpt-4",
        "temperature": 0.7,
        "max_tokens": 4000
    }
    
    orchestrator = WorkflowOrchestratorAgent(orchestrator_config)
    
    # Create execution context
    from app.nodes.interfaces import NodeContext
    context = NodeContext(
        workflow_id="generation",
        node_id="orchestrator",
        user_id=str(current_user.id),
        organization_id=request.organization_id,
        workspace_id=request.workspace_id,
        variables={},
        inputs=request.dict(),
        settings={"db": db},
        metadata={}
    )
    
    # Execute orchestrator
    result = await orchestrator.execute(context)
    
    if not result.success:
        raise HTTPException(status_code=400, detail=f"Workflow generation failed: {result.error}")
    
    # Generate workflow ID
    import uuid
    workflow_id = str(uuid.uuid4())
    
    return WorkflowGenerationResponse(
        workflow_id=workflow_id,
        name=result.output.get("name", "Generated Workflow"),
        description=result.output.get("description", ""),
        nodes=result.output.get("nodes", []),
        edges=result.output.get("edges", []),
        metadata=result.output.get("metadata", {})
    )


@router.get("/templates", response_model=List[WorkflowTemplate])
async def get_templates(
    workspace_id: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
    current_user: User = Depends(get_current_user)
):
    """
    Get available workflow templates.

    Args:
        workspace_id: Optional workspace ID filter
        category: Optional category filter
        skip: Number of records to skip
        limit: Maximum number of records to return
        db: MongoDB database
        current_user: Current authenticated user

    Returns:
        List of workflow templates
    """
    if category:
        templates = await workflow_template_crud.get_by_category(
            db, category=category, skip=skip, limit=limit
        )
    elif workspace_id:
        templates = await workflow_template_crud.get_by_workspace(
            db, workspace_id=workspace_id, skip=skip, limit=limit
        )
    else:
        templates = await workflow_template_crud.get_public(
            db, skip=skip, limit=limit
        )

    return templates


@router.get("/templates/{template_id}", response_model=WorkflowTemplate)
async def get_template(
    template_id: str,
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific workflow template.

    Args:
        template_id: Template ID
        db: MongoDB database
        current_user: Current authenticated user

    Returns:
        Workflow template
    """
    template = await workflow_template_crud.get(db, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    return template


@router.post("/templates", response_model=WorkflowTemplate, status_code=201)
async def create_template(
    template: WorkflowTemplateCreate,
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new workflow template.

    Args:
        template: Template creation data
        db: MongoDB database
        current_user: Current authenticated user

    Returns:
        Created template
    """
    db_template = await workflow_template_crud.create(
        db,
        name=template.name,
        description=template.description,
        category=template.category,
        template_data=template.template_data,
        tags=template.tags,
        icon=template.icon,
        is_public=template.is_public,
        workspace_id=template.workspace_id,
        created_by=str(current_user.id),
    )

    return db_template


@router.put("/templates/{template_id}", response_model=WorkflowTemplate)
async def update_template(
    template_id: str,
    template: WorkflowTemplateUpdate,
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
    current_user: User = Depends(get_current_user)
):
    """
    Update a workflow template.

    Args:
        template_id: Template ID
        template: Template update data
        db: MongoDB database
        current_user: Current authenticated user

    Returns:
        Updated template
    """
    updated_template = await workflow_template_crud.update(
        db,
        template_id=template_id,
        name=template.name,
        description=template.description,
        category=template.category,
        template_data=template.template_data,
        tags=template.tags,
        icon=template.icon,
        is_public=template.is_public,
    )

    if not updated_template:
        raise HTTPException(status_code=404, detail="Template not found")

    return updated_template


@router.delete("/templates/{template_id}", status_code=204)
async def delete_template(
    template_id: str,
    db: AsyncIOMotorDatabase = Depends(get_mongodb),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a workflow template.

    Args:
        template_id: Template ID
        db: MongoDB database
        current_user: Current authenticated user
    """
    deleted = await workflow_template_crud.delete(db, template_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Template not found")

    return None


@router.get("/generation-history", response_model=List[Dict[str, Any]])
async def get_generation_history(
    current_user: User = Depends(get_current_user)
):
    """
    Get workflow generation history for the user.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Generation history
    """
    # Create a mock orchestrator to get history
    orchestrator_config = {
        "model": "gpt-4",
        "temperature": 0.7,
        "max_tokens": 4000
    }
    
    orchestrator = WorkflowOrchestratorAgent(orchestrator_config)
    
    # Create execution context
    from app.nodes.interfaces import NodeContext
    context = NodeContext(
        workflow_id="history",
        node_id="orchestrator",
        user_id=str(current_user.id),
        organization_id="",  # Would get from user
        workspace_id=None,
        variables={},
        inputs={},
        settings={},
        metadata={}
    )
    
    # Get generation history
    history = await orchestrator.get_generation_history(context)
    
    return history


@router.post("/manipulate", response_model=WorkflowManipulationResponse)
async def manipulate_workflow(
    request: WorkflowManipulationAction,
    current_user: User = Depends(get_current_user)
):
    """
    Manipulate an existing workflow.
    
    Args:
        request: Workflow manipulation action
        current_user: Current authenticated user
        
    Returns:
        Manipulation result
    """
    # Create a mock orchestrator for testing
    orchestrator_config = {
        "model": "gpt-4",
        "temperature": 0.7,
        "max_tokens": 4000
    }
    
    orchestrator = WorkflowOrchestratorAgent(orchestrator_config)
    
    # Create execution context
    from app.nodes.interfaces import NodeContext
    context = NodeContext(
        workflow_id="manipulation",
        node_id="orchestrator",
        user_id=str(current_user.id),
        organization_id="",  # Would get from user
        workspace_id=None,
        variables={},
        inputs=request.dict(),
        settings={},
        metadata={}
    )
    
    # Execute manipulation
    result = await orchestrator._manipulate_workflow(context)
    
    if not result.success:
        raise HTTPException(status_code=400, detail=f"Workflow manipulation failed: {result.error}")
    
    return WorkflowManipulationResponse(
        success=True,
        message=f"Successfully performed {request.type}",
        modified_nodes=result.output.get("modified_nodes") if "nodes" in result.output else None,
        modified_edges=result.output.get("modified_edges") if "edges" in result.output else None
    )


@router.post("/suggest-improvements", response_model=Dict[str, Any])
async def suggest_improvements(
    workflow_data: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """
    Suggest improvements for a workflow.
    
    Args:
        workflow_data: Workflow definition
        current_user: Current authenticated user
        
    Returns:
        Improvement suggestions
    """
    # Create a mock orchestrator for analysis
    orchestrator_config = {
        "model": "gpt-4",
        "temperature": 0.7,
        "max_tokens": 4000
    }
    
    orchestrator = WorkflowOrchestratorAgent(orchestrator_config)
    
    # Create execution context
    from app.nodes.interfaces import NodeContext
    context = NodeContext(
        workflow_id="suggestions",
        node_id="orchestrator",
        user_id=str(current_user.id),
        organization_id="",  # Would get from user
        workspace_id=None,
        variables={},
        inputs={"workflow_data": workflow_data},
        settings={},
        metadata={}
    )
    
    # Get suggestions
    suggestions = await orchestrator.suggest_improvements(workflow_data)
    
    return suggestions


@router.get("/capabilities", response_model=Dict[str, Any])
async def get_capabilities(
    current_user: User = Depends(get_current_user)
):
    """
    Get orchestrator capabilities and configuration.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Orchestrator capabilities
    """
    return {
        "generation_modes": [mode.value for mode in WorkflowGenerationMode],
        "supported_node_types": ["start_trigger", "agent_action", "script_execution", "content_generator", "social_publisher"],
        "manipulation_actions": ["add_node", "remove_node", "connect_nodes", "move_node", "duplicate_node"],
        "ai_models": ["gpt-3.5", "gpt-4", "claude-3", "claude-2"],
        "features": [
            "Natural language generation",
            "Template-based generation",
            "Visual workflow manipulation",
            "Performance optimization",
            "Best practices validation",
            "Hybrid generation modes"
        ]
    }