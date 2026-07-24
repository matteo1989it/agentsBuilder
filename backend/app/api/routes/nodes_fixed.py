"""
API routes for node management.

Provides endpoints for discovering, configuring, and managing
workflow nodes using the factory pattern system.
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from app.nodes.factory import get_node_registry
from app.nodes.interfaces import NodeCategory, NodeConfiguration
from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/nodes", tags=["nodes"])


class NodeInfo(BaseModel):
    """Node information for API responses."""
    type: str = Field(..., description="Node type identifier")
    name: str = Field(..., description="Human-readable node name")
    description: str = Field(..., description="Node description")
    category: str = Field(..., description="Node category")
    icon: Optional[str] = Field(None, description="Icon identifier")
    color: Optional[str] = Field(None, description="Node color for UI")
    tags: List[str] = Field(default_factory=list, description="Tags for search and filtering")
    config_schema: Dict[str, Any] = Field(default_factory=dict, description="JSON schema for node configuration")
    input_ports: List[Dict[str, Any]] = Field(default_factory=list, description="Input port definitions")
    output_ports: List[Dict[str, Any]] = Field(default_factory=list, description="Output port definitions")


class NodeListResponse(BaseModel):
    """Response model for node list."""
    nodes: List[NodeInfo] = Field(..., description="List of available nodes")
    total: int = Field(..., description="Total number of nodes")
    categories: List[str] = Field(..., description="Available categories")
    tags: List[str] = Field(..., description="Available tags")


@router.get("/", response_model=NodeListResponse)
async def get_nodes(
    category: Optional[str] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get list of available nodes.
    
    Args:
        category: Filter by category
        tag: Filter by tag
        search: Search query for name/description
        current_user: Current authenticated user
        
    Returns:
        List of available nodes
    """
    registry = get_node_registry()
    
    # Filter nodes based on parameters
    filtered_nodes = registry.search_nodes(search, category, [tag] if tag else None)
    
    # Convert to response format
    node_infos = []
    for node_config in filtered_nodes:
        node_info = NodeInfo(
            type=node_config.type,
            name=node_config.name,
            description=node_config.description,
            category=node_config.category.value,
            icon=node_config.icon,
            color=node_config.color,
            config_schema=node_config.config_schema,
            input_ports=node_config.input_ports,
            output_ports=node_config.output_ports,
            tags=node_config.tags
        )
        node_infos.append(node_info)
    
    return NodeListResponse(
        nodes=node_infos,
        total=len(node_infos),
        categories=[cat.value for cat in registry.get_categories()],
        tags=registry.get_tags()
    )


@router.get("/types", response_model=List[str])
async def get_node_types(current_user: User = Depends(get_current_user)):
    """
    Get list of all registered node types.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        List of node type identifiers
    """
    registry = get_node_registry()
    return registry.get_registered_types()


@router.get("/categories", response_model=List[str])
async def get_categories(current_user: User = Depends(get_current_user)):
    """
    Get list of available node categories.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        List of category names
    """
    registry = get_node_registry()
    return [cat.value for cat in registry.get_categories()]


@router.get("/tags", response_model=List[str])
async def get_tags(current_user: User = Depends(get_current_user)):
    """
    Get list of available node tags.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        List of tag names
    """
    registry = get_node_registry()
    return registry.get_tags()


@router.get("/{node_type}", response_model=NodeInfo)
async def get_node_info(
    node_type: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed information about a specific node type.
    
    Args:
        node_type: Node type identifier
        current_user: Current authenticated user
        
    Returns:
        Node configuration information
        
    Raises:
        HTTPException: If node type not found
    """
    registry = get_node_registry()
    
    if not registry.is_registered(node_type):
        raise HTTPException(status_code=404, detail=f"Node type '{node_type}' not found")
    
    node_config = registry.get_node_config(node_type)
    if not node_config:
        raise HTTPException(status_code=404, detail=f"Node configuration for '{node_type}' not found")
    
    return NodeInfo(
        type=node_config.type,
        name=node_config.name,
        description=node_config.description,
        category=node_config.category.value,
        icon=node_config.icon,
        color=node_config.color,
        config_schema=node_config.config_schema,
        input_ports=node_config.input_ports,
        output_ports=node_config.output_ports,
        tags=node_config.tags
    )


@router.get("/category/{category}", response_model=List[NodeInfo])
async def get_nodes_by_category(
    category: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get nodes by category.
    
    Args:
        category: Category name
        current_user: Current authenticated user
        
    Returns:
        List of nodes in specified category
        
    Raises:
        HTTPException: If category is invalid
    """
    registry = get_node_registry()
    
    try:
        category_enum = NodeCategory(category)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
    
    node_types = registry.get_node_types_by_category(category_enum)
    
    # Convert to response format
    node_infos = []
    for node_type in node_types:
        node_config = registry.get_node_config(node_type)
        if node_config:
            node_info = NodeInfo(
                type=node_config.type,
                name=node_config.name,
                description=node_config.description,
                category=node_config.category.value,
                icon=node_config.icon,
                color=node_config.color,
                config_schema=node_config.config_schema,
                input_ports=node_config.input_ports,
                output_ports=node_config.output_ports,
                tags=node_config.tags
            )
            node_infos.append(node_info)
    
    return node_infos


@router.get("/tag/{tag}", response_model=List[NodeInfo])
async def get_nodes_by_tag(
    tag: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get nodes by tag.
    
    Args:
        tag: Tag name
        current_user: Current authenticated user
        
    Returns:
        List of nodes with specified tag
    """
    registry = get_node_registry()
    node_types = registry.get_node_types_by_tag(tag)
    
    # Convert to response format
    node_infos = []
    for node_type in node_types:
        node_config = registry.get_node_config(node_type)
        if node_config:
            node_info = NodeInfo(
                type=node_config.type,
                name=node_config.name,
                description=node_config.description,
                category=node_config.category.value,
                icon=node_config.icon,
                color=node_config.color,
                config_schema=node_config.config_schema,
                input_ports=node_config.input_ports,
                output_ports=node_config.output_ports,
                tags=node_config.tags
            )
            node_infos.append(node_info)
    
    return node_infos


@router.get("/search", response_model=List[NodeInfo])
async def search_nodes(
    q: Optional[str] = None,
    category: Optional[str] = None,
    tags: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """
    Search for nodes.
    
    Args:
        q: Search query for name/description
        category: Filter by category
        tags: Comma-separated list of tags
        current_user: Current authenticated user
        
    Returns:
        List of matching nodes
    """
    registry = get_node_registry()
    
    # Parse tags
    tag_list = [tag.strip() for tag in tags.split(",")] if tags else None
    category_enum = None
    if category:
        try:
            category_enum = NodeCategory(category)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
    
    # Search nodes
    filtered_nodes = registry.search_nodes(q, category_enum, tag_list)
    
    # Convert to response format
    node_infos = []
    for node_config in filtered_nodes:
        node_info = NodeInfo(
                type=node_config.type,
                name=node_config.name,
                description=node_config.description,
                category=node_config.category.value,
                icon=node_config.icon,
                color=node_config.color,
                config_schema=node_config.config_schema,
                input_ports=node_config.input_ports,
                output_ports=node_config.output_ports,
                tags=node_config.tags
            )
            node_infos.append(node_info)
    
    return node_infos


class NodeCreateRequest(BaseModel):
    """Request model for creating a node."""
    type: str = Field(..., description="Node type")
    config: Dict[str, Any] = Field(..., description="Node configuration")
    workflow_id: Optional[str] = Field(None, description="Workflow ID (if adding to existing workflow)")


class NodeCreateResponse(BaseModel):
    """Response model for node creation."""
    node_id: str = Field(..., description="Created node ID")
    node_type: str = Field(..., description="Node type")
    config: Dict[str, Any] = Field(..., description="Node configuration")


@router.post("/create", response_model=NodeCreateResponse)
async def create_node(
    request: NodeCreateRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Create a new node instance.
    
    Args:
        request: Node creation request
        current_user: Current authenticated user
        
    Returns:
        Created node information
        
    Raises:
        HTTPException: If node type not found
    """
    registry = get_node_registry()
    
    if not registry.is_registered(request.type):
        raise HTTPException(status_code=404, detail=f"Node type '{request.type}' not found")
    
    # Validate node configuration
    node_config = registry.get_node_config(request.type)
    if not node_config:
        raise HTTPException(status_code=404, detail=f"Node configuration for '{request.type}' not found")
    
    # In a real implementation, this would save the node to a database
    # For now, just return a mock response
    
    import uuid
    node_id = str(uuid.uuid4())
    
    return NodeCreateResponse(
        node_id=node_id,
        node_type=request.type,
        config=request.config
    )


class NodeValidateRequest(BaseModel):
    """Request model for node validation."""
    type: str = Field(..., description="Node type")
    config: Dict[str, Any] = Field(..., description="Node configuration to validate")


class NodeValidateResponse(BaseModel):
    """Response model for node validation."""
    valid: bool = Field(..., description="Whether configuration is valid")
    errors: List[str] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")


@router.post("/validate", response_model=NodeValidateResponse)
async def validate_node(
    request: NodeValidateRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Validate node configuration.
    
    Args:
        request: Node validation request
        current_user: Current authenticated user
        
    Returns:
        Validation result
        
    Raises:
        HTTPException: If node type not found
    """
    registry = get_node_registry()
    
    if not registry.is_registered(request.type):
        raise HTTPException(status_code=404, detail=f"Node type '{request.type}' not found")
    
    # Create temporary node instance to validate
    try:
        node = registry.create_node(request.type, request.config)
        is_valid, errors = await node.validate(None)  # type: ignore for now
        
        return NodeValidateResponse(
            valid=is_valid,
            errors=errors,
            warnings=[]
        )
    except Exception as e:
        return NodeValidateResponse(
            valid=False,
            errors=[f"Validation error: {str(e)}"],
            warnings=[]
        )