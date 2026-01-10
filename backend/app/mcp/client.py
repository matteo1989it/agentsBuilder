"""
Generic MCP Client

A client for communicating with MCP (Model Context Protocol) servers.
This client can work with ANY MCP server that follows the protocol.

MCP servers expose tools that agents can use. The client:
1. Discovers available tools from the server
2. Validates tool parameters
3. Executes tool calls
4. Returns results to the agent
"""
import logging
from typing import Dict, Any, List, Optional
import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class MCPToolParameter(BaseModel):
    """Definition of a tool parameter."""
    type: str
    required: bool
    description: str


class MCPTool(BaseModel):
    """Definition of an MCP tool."""
    name: str
    description: str
    parameters: Dict[str, MCPToolParameter]


class MCPServerConfig(BaseModel):
    """Configuration for an MCP server connection."""
    url: str = Field(..., description="Base URL of the MCP server")
    timeout: int = Field(default=30, description="Request timeout in seconds")
    headers: Optional[Dict[str, str]] = Field(default=None, description="Additional headers")


class MCPClient:
    """
    Generic client for MCP servers.

    This client can communicate with any MCP server that implements the protocol.
    It handles tool discovery, validation, and execution.
    """

    def __init__(self, config: MCPServerConfig):
        """
        Initialize MCP client.

        Args:
            config: Server configuration
        """
        self.config = config
        self.base_url = config.url.rstrip('/')
        self.timeout = config.timeout
        self.headers = config.headers or {}
        self._tools_cache: Optional[List[MCPTool]] = None

    async def health_check(self) -> bool:
        """
        Check if the MCP server is accessible.

        Returns:
            True if server is healthy, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    f"{self.base_url}/health",
                    headers=self.headers
                )
                response.raise_for_status()

                data = response.json()
                return data.get("status") in ["healthy", "degraded"]

        except Exception as e:
            logger.error(f"MCP server health check failed: {e}")
            return False

    async def discover_tools(self, force_refresh: bool = False) -> List[MCPTool]:
        """
        Discover available tools from the MCP server.

        Args:
            force_refresh: Force refresh of cached tools

        Returns:
            List of available tools

        Raises:
            httpx.HTTPError: If discovery fails
        """
        # Return cached tools if available
        if self._tools_cache is not None and not force_refresh:
            return self._tools_cache

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                logger.info(f"Discovering tools from MCP server: {self.base_url}")

                response = await client.get(
                    f"{self.base_url}/tools",
                    headers=self.headers
                )
                response.raise_for_status()

                data = response.json()
                tools_data = data.get("tools", [])

                # Parse tools
                tools = []
                for tool_data in tools_data:
                    # Convert parameters to MCPToolParameter objects
                    parameters = {}
                    for param_name, param_info in tool_data.get("parameters", {}).items():
                        parameters[param_name] = MCPToolParameter(
                            type=param_info.get("type", "string"),
                            required=param_info.get("required", False),
                            description=param_info.get("description", "")
                        )

                    tool = MCPTool(
                        name=tool_data["name"],
                        description=tool_data["description"],
                        parameters=parameters
                    )
                    tools.append(tool)

                # Cache tools
                self._tools_cache = tools

                logger.info(f"Discovered {len(tools)} tools from MCP server")
                return tools

        except Exception as e:
            logger.error(f"Failed to discover tools from MCP server: {e}")
            raise

    async def get_tool(self, tool_name: str) -> Optional[MCPTool]:
        """
        Get a specific tool by name.

        Args:
            tool_name: Name of the tool

        Returns:
            Tool definition or None if not found
        """
        tools = await self.discover_tools()
        return next((tool for tool in tools if tool.name == tool_name), None)

    def validate_parameters(
        self,
        tool: MCPTool,
        parameters: Dict[str, Any]
    ) -> tuple[bool, Optional[str]]:
        """
        Validate parameters for a tool call.

        Args:
            tool: Tool definition
            parameters: Parameters to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check required parameters
        for param_name, param_def in tool.parameters.items():
            if param_def.required and param_name not in parameters:
                return False, f"Missing required parameter: {param_name}"

        # Check for unknown parameters
        for param_name in parameters.keys():
            if param_name not in tool.parameters:
                logger.warning(f"Unknown parameter: {param_name} for tool {tool.name}")

        return True, None

    async def call_tool(
        self,
        tool_name: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a tool call on the MCP server.

        Args:
            tool_name: Name of the tool to call
            parameters: Tool parameters

        Returns:
            Tool execution result

        Raises:
            ValueError: If tool not found or parameters invalid
            httpx.HTTPError: If tool call fails
        """
        parameters = parameters or {}

        # Get tool definition
        tool = await self.get_tool(tool_name)
        if tool is None:
            raise ValueError(f"Tool not found: {tool_name}")

        # Validate parameters
        is_valid, error_message = self.validate_parameters(tool, parameters)
        if not is_valid:
            raise ValueError(f"Invalid parameters: {error_message}")

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                logger.info(f"Calling MCP tool: {tool_name}")

                response = await client.post(
                    f"{self.base_url}/tools/{tool_name}",
                    json=parameters,
                    headers={**self.headers, "Content-Type": "application/json"}
                )
                response.raise_for_status()

                result = response.json()
                logger.info(f"MCP tool call successful: {tool_name}")

                return result

        except httpx.HTTPError as e:
            logger.error(f"MCP tool call failed: {tool_name} - {e}")
            raise

    async def get_tools_for_agent(self) -> List[Dict[str, Any]]:
        """
        Get tools in a format suitable for LangChain agents.

        Returns:
            List of tool definitions for LangChain
        """
        tools = await self.discover_tools()

        langchain_tools = []
        for tool in tools:
            # Convert to LangChain tool format
            langchain_tool = {
                "name": tool.name,
                "description": tool.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        param_name: {
                            "type": param_def.type,
                            "description": param_def.description
                        }
                        for param_name, param_def in tool.parameters.items()
                    },
                    "required": [
                        param_name
                        for param_name, param_def in tool.parameters.items()
                        if param_def.required
                    ]
                }
            }
            langchain_tools.append(langchain_tool)

        return langchain_tools


class MCPClientManager:
    """
    Manager for multiple MCP client connections.

    Agents can use multiple MCP servers. This manager handles
    creating and caching connections to different servers.
    """

    def __init__(self):
        """Initialize MCP client manager."""
        self._clients: Dict[str, MCPClient] = {}

    def get_client(self, server_name: str, config: MCPServerConfig) -> MCPClient:
        """
        Get or create an MCP client for a server.

        Args:
            server_name: Unique name for the server
            config: Server configuration

        Returns:
            MCP client instance
        """
        if server_name not in self._clients:
            logger.info(f"Creating new MCP client for: {server_name}")
            self._clients[server_name] = MCPClient(config)
        else:
            # Update config if changed
            client = self._clients[server_name]
            if client.config.url != config.url:
                logger.info(f"Updating MCP client config for: {server_name}")
                self._clients[server_name] = MCPClient(config)

        return self._clients[server_name]

    async def discover_all_tools(self) -> Dict[str, List[MCPTool]]:
        """
        Discover tools from all registered servers.

        Returns:
            Dictionary mapping server name to list of tools
        """
        all_tools = {}
        for server_name, client in self._clients.items():
            try:
                tools = await client.discover_tools()
                all_tools[server_name] = tools
            except Exception as e:
                logger.error(f"Failed to discover tools from {server_name}: {e}")
                all_tools[server_name] = []

        return all_tools

    async def health_check_all(self) -> Dict[str, bool]:
        """
        Check health of all registered servers.

        Returns:
            Dictionary mapping server name to health status
        """
        health_status = {}
        for server_name, client in self._clients.items():
            health_status[server_name] = await client.health_check()

        return health_status


# Global MCP client manager instance
mcp_manager = MCPClientManager()
