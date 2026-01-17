"""
MCP Server Management API Routes.

Endpoints for managing MCP (Model Context Protocol) servers:
- List MCP servers
- Create/update/delete MCP servers
- Discover tools from servers
- Health check servers
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field, HttpUrl
from bson import ObjectId

from app.auth.dependencies import require_auth
from app.utils.database import get_mongodb
from app.mcp.client import MCPClient, MCPServerConfig, mcp_manager

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


# Pydantic models
class MCPServerCreate(BaseModel):
    """Request model for creating an MCP server."""
    name: str = Field(..., description="Unique name for the server")
    description: str = Field(..., description="Server description")
    url: HttpUrl = Field(..., description="Base URL of the MCP server")
    timeout: int = Field(default=30, ge=5, le=300, description="Request timeout in seconds")
    headers: Optional[Dict[str, str]] = Field(default=None, description="Additional headers")
    enabled: bool = Field(default=True, description="Whether the server is enabled")


class MCPServerUpdate(BaseModel):
    """Request model for updating an MCP server."""
    name: Optional[str] = None
    description: Optional[str] = None
    url: Optional[HttpUrl] = None
    timeout: Optional[int] = Field(default=None, ge=5, le=300)
    headers: Optional[Dict[str, str]] = None
    enabled: Optional[bool] = None


class MCPServerResponse(BaseModel):
    """Response model for MCP server."""
    id: str = Field(..., validation_alias="_id", serialization_alias="_id")
    org_id: str
    name: str
    description: str
    url: str
    timeout: int
    headers: Optional[Dict[str, str]] = None
    enabled: bool
    created_at: str
    updated_at: str

    model_config = {"populate_by_name": True, "by_alias": True}


class MCPToolResponse(BaseModel):
    """Response model for MCP tool."""
    name: str
    description: str
    parameters: Dict[str, Any]


class MCPHealthResponse(BaseModel):
    """Response model for MCP server health check."""
    server_id: str
    server_name: str
    is_healthy: bool
    message: Optional[str] = None


# Routes
@router.get("/servers", response_model=List[MCPServerResponse])
async def list_mcp_servers(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    List all MCP servers for the user's organization.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User not associated with an organization")

    cursor = db.mcp_servers.find({"org_id": ObjectId(org_id)})
    servers = []
    async for server in cursor:
        server["_id"] = str(server["_id"])
        server["org_id"] = str(server["org_id"])
        server["created_at"] = server["created_at"].isoformat()
        server["updated_at"] = server["updated_at"].isoformat()
        servers.append(MCPServerResponse(**server))

    return servers


@router.post("/servers", response_model=MCPServerResponse, status_code=201)
async def create_mcp_server(
    server_data: MCPServerCreate,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Create a new MCP server configuration.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User not associated with an organization")

    # Check if server name already exists for this org
    existing = await db.mcp_servers.find_one({
        "org_id": ObjectId(org_id),
        "name": server_data.name
    })
    if existing:
        raise HTTPException(status_code=400, detail=f"MCP server with name '{server_data.name}' already exists")

    # Test connection to server
    config = MCPServerConfig(
        url=str(server_data.url),
        timeout=server_data.timeout,
        headers=server_data.headers
    )
    client = MCPClient(config)

    # Try to discover tools (validates connection)
    try:
        await client.health_check()
        await client.discover_tools()
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to connect to MCP server: {str(e)}"
        )

    # Create server document
    from datetime import datetime
    server_doc = {
        "org_id": ObjectId(org_id),
        "name": server_data.name,
        "description": server_data.description,
        "url": str(server_data.url),
        "timeout": server_data.timeout,
        "headers": server_data.headers,
        "enabled": server_data.enabled,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "created_by": ObjectId(current_user["_id"])
    }

    result = await db.mcp_servers.insert_one(server_doc)
    server_doc["_id"] = str(result.inserted_id)
    server_doc["org_id"] = str(server_doc["org_id"])
    server_doc["created_at"] = server_doc["created_at"].isoformat()
    server_doc["updated_at"] = server_doc["updated_at"].isoformat()

    return MCPServerResponse(**server_doc)


@router.get("/servers/{server_id}", response_model=MCPServerResponse)
async def get_mcp_server(
    server_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Get a specific MCP server by ID.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User not associated with an organization")

    server = await db.mcp_servers.find_one({
        "_id": ObjectId(server_id),
        "org_id": ObjectId(org_id)
    })

    if not server:
        raise HTTPException(status_code=404, detail="MCP server not found")

    server["_id"] = str(server["_id"])
    server["org_id"] = str(server["org_id"])
    server["created_at"] = server["created_at"].isoformat()
    server["updated_at"] = server["updated_at"].isoformat()

    return MCPServerResponse(**server)


@router.put("/servers/{server_id}", response_model=MCPServerResponse)
async def update_mcp_server(
    server_id: str,
    server_data: MCPServerUpdate,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Update an existing MCP server.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User not associated with an organization")

    # Get existing server
    server = await db.mcp_servers.find_one({
        "_id": ObjectId(server_id),
        "org_id": ObjectId(org_id)
    })

    if not server:
        raise HTTPException(status_code=404, detail="MCP server not found")

    # Build update document
    update_doc = {}
    if server_data.name is not None:
        # Check name uniqueness
        existing = await db.mcp_servers.find_one({
            "org_id": ObjectId(org_id),
            "name": server_data.name,
            "_id": {"$ne": ObjectId(server_id)}
        })
        if existing:
            raise HTTPException(status_code=400, detail=f"MCP server with name '{server_data.name}' already exists")
        update_doc["name"] = server_data.name

    if server_data.description is not None:
        update_doc["description"] = server_data.description
    if server_data.url is not None:
        update_doc["url"] = str(server_data.url)
    if server_data.timeout is not None:
        update_doc["timeout"] = server_data.timeout
    if server_data.headers is not None:
        update_doc["headers"] = server_data.headers
    if server_data.enabled is not None:
        update_doc["enabled"] = server_data.enabled

    if not update_doc:
        raise HTTPException(status_code=400, detail="No fields to update")

    # Test connection if URL changed
    if "url" in update_doc or "timeout" in update_doc or "headers" in update_doc:
        config = MCPServerConfig(
            url=update_doc.get("url", server["url"]),
            timeout=update_doc.get("timeout", server["timeout"]),
            headers=update_doc.get("headers", server.get("headers"))
        )
        client = MCPClient(config)

        try:
            await client.health_check()
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to connect to updated MCP server: {str(e)}"
            )

    # Update server
    from datetime import datetime
    update_doc["updated_at"] = datetime.utcnow()

    await db.mcp_servers.update_one(
        {"_id": ObjectId(server_id)},
        {"$set": update_doc}
    )

    # Get updated server
    updated_server = await db.mcp_servers.find_one({"_id": ObjectId(server_id)})
    updated_server["_id"] = str(updated_server["_id"])
    updated_server["org_id"] = str(updated_server["org_id"])
    updated_server["created_at"] = updated_server["created_at"].isoformat()
    updated_server["updated_at"] = updated_server["updated_at"].isoformat()

    return MCPServerResponse(**updated_server)


@router.delete("/servers/{server_id}", status_code=204)
async def delete_mcp_server(
    server_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Delete an MCP server.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User not associated with an organization")

    result = await db.mcp_servers.delete_one({
        "_id": ObjectId(server_id),
        "org_id": ObjectId(org_id)
    })

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="MCP server not found")


@router.get("/servers/{server_id}/tools", response_model=List[MCPToolResponse])
async def discover_server_tools(
    server_id: str,
    force_refresh: bool = False,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Discover available tools from an MCP server.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User not associated with an organization")

    # Get server
    server = await db.mcp_servers.find_one({
        "_id": ObjectId(server_id),
        "org_id": ObjectId(org_id)
    })

    if not server:
        raise HTTPException(status_code=404, detail="MCP server not found")

    if not server.get("enabled", True):
        raise HTTPException(status_code=400, detail="MCP server is disabled")

    # Create client and discover tools
    config = MCPServerConfig(
        url=server["url"],
        timeout=server.get("timeout", 30),
        headers=server.get("headers")
    )
    client = mcp_manager.get_client(server["name"], config)

    try:
        tools = await client.discover_tools(force_refresh=force_refresh)
        return [
            MCPToolResponse(
                name=tool.name,
                description=tool.description,
                parameters={
                    name: {
                        "type": param.type,
                        "required": param.required,
                        "description": param.description
                    }
                    for name, param in tool.parameters.items()
                }
            )
            for tool in tools
        ]
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to discover tools: {str(e)}"
        )


@router.get("/servers/{server_id}/health", response_model=MCPHealthResponse)
async def check_server_health(
    server_id: str,
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Check health status of an MCP server.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User not associated with an organization")

    # Get server
    server = await db.mcp_servers.find_one({
        "_id": ObjectId(server_id),
        "org_id": ObjectId(org_id)
    })

    if not server:
        raise HTTPException(status_code=404, detail="MCP server not found")

    # Create client and check health
    config = MCPServerConfig(
        url=server["url"],
        timeout=server.get("timeout", 30),
        headers=server.get("headers")
    )
    client = MCPClient(config)

    try:
        is_healthy = await client.health_check()
        return MCPHealthResponse(
            server_id=str(server["_id"]),
            server_name=server["name"],
            is_healthy=is_healthy,
            message="Server is healthy" if is_healthy else "Server is not responding"
        )
    except Exception as e:
        return MCPHealthResponse(
            server_id=str(server["_id"]),
            server_name=server["name"],
            is_healthy=False,
            message=f"Health check failed: {str(e)}"
        )


@router.post("/servers/batch-health", response_model=List[MCPHealthResponse])
async def check_all_servers_health(
    current_user: Dict[str, Any] = Depends(require_auth),
    db: AsyncIOMotorDatabase = Depends(get_mongodb)
):
    """
    Check health status of all MCP servers for the organization.
    """
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="User not associated with an organization")

    cursor = db.mcp_servers.find({"org_id": ObjectId(org_id)})
    health_statuses = []

    async for server in cursor:
        config = MCPServerConfig(
            url=server["url"],
            timeout=server.get("timeout", 30),
            headers=server.get("headers")
        )
        client = MCPClient(config)

        try:
            is_healthy = await client.health_check()
            health_statuses.append(MCPHealthResponse(
                server_id=str(server["_id"]),
                server_name=server["name"],
                is_healthy=is_healthy,
                message="Server is healthy" if is_healthy else "Server is not responding"
            ))
        except Exception as e:
            health_statuses.append(MCPHealthResponse(
                server_id=str(server["_id"]),
                server_name=server["name"],
                is_healthy=False,
                message=f"Health check failed: {str(e)}"
            ))

    return health_statuses
