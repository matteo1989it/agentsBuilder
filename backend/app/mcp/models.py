"""
MCP Configuration Models

Models for configuring MCP (Model Context Protocol) server connections.
Supports both STDIO and HTTP transports for MCP-compliant servers.
"""
from typing import Dict, List, Optional, Literal
from pydantic import BaseModel, Field, model_validator


class MCPServerConfig(BaseModel):
    """
    Configuration for connecting to an MCP server.

    Supports two transport types:
    - STDIO: Spawns a subprocess and communicates via stdin/stdout
    - HTTP: Connects to a remote HTTP server using SSE/Streamable HTTP

    The transport type is auto-detected based on which fields are provided:
    - If 'command' is set -> STDIO transport
    - If 'url' is set -> HTTP transport
    """
    name: str = Field(..., description="Unique name for this MCP server")
    transport: Literal["stdio", "http"] = Field(
        default="http",
        description="Transport type: 'stdio' for subprocess, 'http' for remote server"
    )

    # STDIO transport configuration
    command: Optional[str] = Field(
        default=None,
        description="Command to execute for STDIO transport (e.g., 'python', 'node')"
    )
    args: List[str] = Field(
        default_factory=list,
        description="Command line arguments for the STDIO command"
    )
    env: Optional[Dict[str, str]] = Field(
        default=None,
        description="Environment variables for the STDIO subprocess"
    )
    cwd: Optional[str] = Field(
        default=None,
        description="Working directory for the STDIO subprocess"
    )

    # HTTP transport configuration
    url: Optional[str] = Field(
        default=None,
        description="Base URL for HTTP transport (e.g., 'http://localhost:8001')"
    )
    headers: Optional[Dict[str, str]] = Field(
        default=None,
        description="Additional HTTP headers for requests"
    )
    timeout: int = Field(
        default=30,
        ge=5,
        le=300,
        description="Request timeout in seconds"
    )

    @model_validator(mode='after')
    def validate_transport_config(self) -> 'MCPServerConfig':
        """Validate that appropriate fields are set for the transport type."""
        # Auto-detect transport from provided fields
        has_command = self.command is not None
        has_url = self.url is not None

        if has_command and has_url:
            raise ValueError("Cannot specify both 'command' (STDIO) and 'url' (HTTP)")

        if has_command:
            self.transport = "stdio"
        elif has_url:
            self.transport = "http"

        # Validate required fields for transport type
        if self.transport == "stdio" and not self.command:
            raise ValueError("STDIO transport requires 'command' to be set")

        if self.transport == "http" and not self.url:
            raise ValueError("HTTP transport requires 'url' to be set")

        return self

    def is_stdio(self) -> bool:
        """Check if this config uses STDIO transport."""
        return self.transport == "stdio"

    def is_http(self) -> bool:
        """Check if this config uses HTTP transport."""
        return self.transport == "http"


class MCPToolParameter(BaseModel):
    """Definition of a tool parameter."""
    type: str = Field(default="string", description="Parameter type")
    required: bool = Field(default=False, description="Whether parameter is required")
    description: str = Field(default="", description="Parameter description")


class MCPTool(BaseModel):
    """Definition of an MCP tool."""
    name: str = Field(..., description="Tool name")
    description: str = Field(..., description="Tool description")
    parameters: Dict[str, MCPToolParameter] = Field(
        default_factory=dict,
        description="Tool parameters"
    )

    @classmethod
    def from_mcp_tool(cls, mcp_tool) -> 'MCPTool':
        """
        Create MCPTool from MCP SDK Tool type.

        Args:
            mcp_tool: Tool from mcp.types.Tool

        Returns:
            MCPTool instance
        """
        # Extract parameters from JSON schema
        parameters = {}
        if mcp_tool.inputSchema:
            properties = mcp_tool.inputSchema.get("properties", {})
            required_params = mcp_tool.inputSchema.get("required", [])

            for param_name, param_schema in properties.items():
                parameters[param_name] = MCPToolParameter(
                    type=param_schema.get("type", "string"),
                    required=param_name in required_params,
                    description=param_schema.get("description", "")
                )

        return cls(
            name=mcp_tool.name,
            description=mcp_tool.description or "",
            parameters=parameters
        )
