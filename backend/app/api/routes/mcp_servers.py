"""
MCP Server Management API Routes.

Endpoints for managing MCP (Model Context Protocol) servers:
- List MCP servers
- Create/update/delete MCP servers
- Discover tools from servers
- Health check servers
"""

from typing import List, Dict, Any, Optional, Literal
from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field, HttpUrl, model_validator
from bson import ObjectId

from app.auth.dependencies import require_auth
from app.utils.database import get_mongodb
from app.mcp.client import MCPClient, mcp_manager
from app.mcp.models import MCPServerConfig

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


# Pydantic models
class MCPServerCreate(BaseModel):
    """Request model for creating an MCP server.

    Supports two transport types:
    - HTTP: Requires 'url' field
    - STDIO: Requires 'command' field
    """
    name: str = Field(..., description="Unique name for the server")
    description: str = Field(..., description="Server description")
    transport: Literal["http", "stdio"] = Field(default="http", description="Transport type")

    # HTTP transport fields
    url: Optional[HttpUrl] = Field(default=None, description="Base URL for HTTP transport")
    headers: Optional[Dict[str, str]] = Field(default=None, description="HTTP headers")
    timeout: int = Field(default=30, ge=5, le=300, description="Request timeout in seconds")

    # STDIO transport fields
    command: Optional[str] = Field(default=None, description="Command for STDIO transport")
    args: List[str] = Field(default_factory=list, description="Command arguments")
    env: Optional[Dict[str, str]] = Field(default=None, description="Environment variables")
    cwd: Optional[str] = Field(default=None, description="Working directory")

    enabled: bool = Field(default=True, description="Whether the server is enabled")

    @model_validator(mode='after')
    def validate_transport_fields(self) -> 'MCPServerCreate':
        """Validate that required fields are set for the transport type."""
        if self.transport == "http" and not self.url:
            raise ValueError("HTTP transport requires 'url' field")
        if self.transport == "stdio" and not self.command:
            raise ValueError("STDIO transport requires 'command' field")
        return self


class MCPServerUpdate(BaseModel):
    """Request model for updating an MCP server."""
    name: Optional[str] = None
    description: Optional[str] = None
    transport: Optional[Literal["http", "stdio"]] = None

    # HTTP transport fields
    url: Optional[HttpUrl] = None
    headers: Optional[Dict[str, str]] = None
    timeout: Optional[int] = Field(default=None, ge=5, le=300)

    # STDIO transport fields
    command: Optional[str] = None
    args: Optional[List[str]] = None
    env: Optional[Dict[str, str]] = None
    cwd: Optional[str] = None

    enabled: Optional[bool] = None


class MCPServerResponse(BaseModel):
    """Response model for MCP server."""
    id: str = Field(..., validation_alias="_id", serialization_alias="_id")
    org_id: str
    name: str
    description: str
    transport: str = Field(default="http")

    # HTTP transport fields
    url: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    timeout: int = 30

    # STDIO transport fields
    command: Optional[str] = None
    args: List[str] = Field(default_factory=list)
    env: Optional[Dict[str, str]] = None
    cwd: Optional[str] = None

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

    Supports both HTTP and STDIO transport types:
    - HTTP: Connects to a remote MCP server via URL
    - STDIO: Spawns a local subprocess and communicates via stdin/stdout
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

    # Build MCPServerConfig based on transport type
    config_data = {"name": server_data.name}
    if server_data.transport == "http":
        config_data["transport"] = "http"
        config_data["url"] = str(server_data.url)
        config_data["timeout"] = server_data.timeout
        if server_data.headers:
            config_data["headers"] = server_data.headers
    else:  # stdio
        config_data["transport"] = "stdio"
        config_data["command"] = server_data.command
        config_data["args"] = server_data.args
        if server_data.env:
            config_data["env"] = server_data.env
        if server_data.cwd:
            config_data["cwd"] = server_data.cwd

    config = MCPServerConfig(**config_data)
    client = MCPClient(config)

    # Try to discover tools (validates connection)
    try:
        await client.health_check()
        await client.discover_tools()
    except Exception as e:
        # Clean up client
        await client.close()
        raise HTTPException(
            status_code=400,
            detail=f"Failed to connect to MCP server: {str(e)}"
        )

    # Clean up client after validation
    await client.close()

    # Create server document
    from datetime import datetime
    server_doc = {
        "org_id": ObjectId(org_id),
        "name": server_data.name,
        "description": server_data.description,
        "transport": server_data.transport,
        # HTTP fields
        "url": str(server_data.url) if server_data.url else None,
        "headers": server_data.headers,
        "timeout": server_data.timeout,
        # STDIO fields
        "command": server_data.command,
        "args": server_data.args,
        "env": server_data.env,
        "cwd": server_data.cwd,
        # Common fields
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
    if server_data.transport is not None:
        update_doc["transport"] = server_data.transport

    # HTTP fields
    if server_data.url is not None:
        update_doc["url"] = str(server_data.url)
    if server_data.timeout is not None:
        update_doc["timeout"] = server_data.timeout
    if server_data.headers is not None:
        update_doc["headers"] = server_data.headers

    # STDIO fields
    if server_data.command is not None:
        update_doc["command"] = server_data.command
    if server_data.args is not None:
        update_doc["args"] = server_data.args
    if server_data.env is not None:
        update_doc["env"] = server_data.env
    if server_data.cwd is not None:
        update_doc["cwd"] = server_data.cwd

    if server_data.enabled is not None:
        update_doc["enabled"] = server_data.enabled

    if not update_doc:
        raise HTTPException(status_code=400, detail="No fields to update")

    # Determine transport type for validation
    transport = update_doc.get("transport", server.get("transport", "http"))
    needs_connection_test = False

    if transport == "http":
        # Check if HTTP-related fields changed
        http_fields = ["url", "timeout", "headers"]
        if any(f in update_doc for f in http_fields):
            needs_connection_test = True
    else:  # stdio
        # Check if STDIO-related fields changed
        stdio_fields = ["command", "args", "env", "cwd"]
        if any(f in update_doc for f in stdio_fields):
            needs_connection_test = True

    # Also test if transport type changed
    if "transport" in update_doc:
        needs_connection_test = True

    if needs_connection_test:
        # Build config for testing
        config_data = {"name": update_doc.get("name", server["name"])}

        if transport == "http":
            config_data["transport"] = "http"
            config_data["url"] = update_doc.get("url", server.get("url"))
            config_data["timeout"] = update_doc.get("timeout", server.get("timeout", 30))
            headers = update_doc.get("headers", server.get("headers"))
            if headers:
                config_data["headers"] = headers
        else:  # stdio
            config_data["transport"] = "stdio"
            config_data["command"] = update_doc.get("command", server.get("command"))
            config_data["args"] = update_doc.get("args", server.get("args", []))
            env = update_doc.get("env", server.get("env"))
            if env:
                config_data["env"] = env
            cwd = update_doc.get("cwd", server.get("cwd"))
            if cwd:
                config_data["cwd"] = cwd

        config = MCPServerConfig(**config_data)
        client = MCPClient(config)

        try:
            await client.health_check()
            await client.close()
        except Exception as e:
            await client.close()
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


def _build_mcp_config_from_server(server: Dict[str, Any]) -> MCPServerConfig:
    """Build MCPServerConfig from server document."""
    config_data = {"name": server["name"]}
    transport = server.get("transport", "http")

    if transport == "stdio":
        config_data["transport"] = "stdio"
        config_data["command"] = server.get("command")
        config_data["args"] = server.get("args", [])
        if server.get("env"):
            config_data["env"] = server["env"]
        if server.get("cwd"):
            config_data["cwd"] = server["cwd"]
    else:  # http
        config_data["transport"] = "http"
        config_data["url"] = server.get("url")
        config_data["timeout"] = server.get("timeout", 30)
        if server.get("headers"):
            config_data["headers"] = server["headers"]

    return MCPServerConfig(**config_data)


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
    config = _build_mcp_config_from_server(server)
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
    Check health status of an MCP server using MCP ping.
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
    config = _build_mcp_config_from_server(server)
    client = MCPClient(config)

    try:
        is_healthy = await client.health_check()
        await client.close()
        return MCPHealthResponse(
            server_id=str(server["_id"]),
            server_name=server["name"],
            is_healthy=is_healthy,
            message="Server is healthy" if is_healthy else "Server is not responding"
        )
    except Exception as e:
        await client.close()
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
        config = _build_mcp_config_from_server(server)
        client = MCPClient(config)

        try:
            is_healthy = await client.health_check()
            await client.close()
            health_statuses.append(MCPHealthResponse(
                server_id=str(server["_id"]),
                server_name=server["name"],
                is_healthy=is_healthy,
                message="Server is healthy" if is_healthy else "Server is not responding"
            ))
        except Exception as e:
            await client.close()
            health_statuses.append(MCPHealthResponse(
                server_id=str(server["_id"]),
                server_name=server["name"],
                is_healthy=False,
                message=f"Health check failed: {str(e)}"
            ))

    return health_statuses
