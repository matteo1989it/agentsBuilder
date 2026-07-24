"""
MCP Client - MCP Standard Compliant

A client for communicating with MCP (Model Context Protocol) servers.
Uses the official MCP SDK for proper JSON-RPC communication.

Supports:
- STDIO transport: Spawn subprocess, communicate via stdin/stdout
- HTTP transport: SSE/Streamable HTTP for remote servers

This client can work with ANY MCP-compliant server.
"""
import logging
import asyncio
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager, AsyncExitStack

from mcp.client.session import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.streamable_http import streamable_http_client
from mcp.client.sse import sse_client
import mcp.types as mcp_types

from app.mcp.models import MCPServerConfig, MCPTool, MCPToolParameter

logger = logging.getLogger(__name__)


class MCPClientSession:
    """
    Wrapper around MCP ClientSession for easier management.

    Handles the lifecycle of MCP connections and provides a clean API
    for tool discovery and execution.
    """

    def __init__(self, config: MCPServerConfig):
        """
        Initialize MCP client session.

        Args:
            config: Server configuration
        """
        self.config = config
        self._session: Optional[ClientSession] = None
        self._read_stream = None
        self._write_stream = None
        self._exit_stack: Optional[AsyncExitStack] = None
        self._tools_cache: Optional[List[MCPTool]] = None
        self._connected = False

    async def connect(self) -> None:
        """
        Establish connection to the MCP server.

        For STDIO: Spawns subprocess and initializes communication
        For HTTP: Connects to remote server via SSE/Streamable HTTP
        """
        if self._connected:
            return

        try:
            if self.config.is_stdio():
                await self._connect_stdio()
            else:
                await self._connect_http()

            self._connected = True
            logger.info(f"Connected to MCP server: {self.config.name}")

        except Exception as e:
            logger.error(f"Failed to connect to MCP server {self.config.name}: {e}")
            # Clean up exit stack if connection failed
            if self._exit_stack:
                try:
                    await self._exit_stack.aclose()
                except Exception as cleanup_error:
                    logger.debug(f"Error during cleanup after connection failure: {cleanup_error}")
                self._exit_stack = None
            self._session = None
            self._read_stream = None
            self._write_stream = None
            raise

    async def _connect_stdio(self) -> None:
        """Connect using STDIO transport."""
        server_params = StdioServerParameters(
            command=self.config.command,
            args=self.config.args,
            env=self.config.env,
            cwd=self.config.cwd
        )

        # Use AsyncExitStack to properly manage context managers
        self._exit_stack = AsyncExitStack()
        await self._exit_stack.__aenter__()

        # Enter the stdio client context manager
        self._read_stream, self._write_stream = await self._exit_stack.enter_async_context(
            stdio_client(server_params)
        )

        # Create and initialize session
        self._session = ClientSession(self._read_stream, self._write_stream)
        await self._exit_stack.enter_async_context(self._session)
        await self._session.initialize()

    async def _connect_http(self) -> None:
        """Connect using HTTP transport (Streamable HTTP or SSE)."""
        import httpx

        url = self.config.url

        # Use AsyncExitStack to properly manage context managers
        self._exit_stack = AsyncExitStack()
        await self._exit_stack.__aenter__()

        # Try streamable HTTP first (newer protocol)
        try:
            # Pass custom headers via httpx.AsyncClient
            http_client = httpx.AsyncClient(
                headers=self.config.headers or {},
                timeout=httpx.Timeout(self.config.timeout or 30)
            )
            # Register httpx client for cleanup
            await self._exit_stack.enter_async_context(http_client)

            self._read_stream, self._write_stream, _ = await self._exit_stack.enter_async_context(
                streamable_http_client(
                    url=url,
                    http_client=http_client,
                    terminate_on_close=True
                )
            )
        except Exception as e:
            logger.debug(f"Streamable HTTP failed, trying SSE: {e}")
            # Close the current exit stack and create a new one for SSE
            await self._exit_stack.aclose()
            self._exit_stack = AsyncExitStack()
            await self._exit_stack.__aenter__()

            # Fall back to SSE
            self._read_stream, self._write_stream = await self._exit_stack.enter_async_context(
                sse_client(
                    url=url,
                    headers=self.config.headers,
                    timeout=self.config.timeout
                )
            )

        # Create and initialize session
        self._session = ClientSession(self._read_stream, self._write_stream)
        await self._exit_stack.enter_async_context(self._session)
        await self._session.initialize()

    async def disconnect(self) -> None:
        """Close the connection to the MCP server."""
        if not self._connected:
            return

        try:
            # AsyncExitStack handles closing all context managers in reverse order
            if self._exit_stack:
                await self._exit_stack.aclose()
                self._exit_stack = None

            self._session = None
            self._read_stream = None
            self._write_stream = None
            self._connected = False
            self._tools_cache = None

            logger.info(f"Disconnected from MCP server: {self.config.name}")

        except Exception as e:
            logger.error(f"Error disconnecting from MCP server {self.config.name}: {e}")
            # Reset state even on error to allow reconnection
            self._exit_stack = None
            self._session = None
            self._read_stream = None
            self._write_stream = None
            self._connected = False
            self._tools_cache = None
            raise

    async def health_check(self) -> bool:
        """
        Check if the MCP server is healthy via ping.

        Returns:
            True if server responds to ping, False otherwise
        """
        if not self._connected or not self._session:
            return False

        try:
            await self._session.send_ping()
            return True
        except Exception as e:
            logger.warning(f"MCP server ping failed: {e}")
            return False

    async def discover_tools(self, force_refresh: bool = False) -> List[MCPTool]:
        """
        Discover available tools from the MCP server.

        Args:
            force_refresh: Force refresh of cached tools

        Returns:
            List of available tools
        """
        if self._tools_cache is not None and not force_refresh:
            return self._tools_cache

        if not self._connected or not self._session:
            raise RuntimeError("Not connected to MCP server")

        try:
            result = await self._session.list_tools()

            # Convert MCP SDK tools to our MCPTool format
            tools = []
            for mcp_tool in result.tools:
                tool = MCPTool.from_mcp_tool(mcp_tool)
                tools.append(tool)

            self._tools_cache = tools
            logger.info(f"Discovered {len(tools)} tools from MCP server: {self.config.name}")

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

    async def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a tool call on the MCP server.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Tool execution result

        Raises:
            RuntimeError: If not connected
            ValueError: If tool call fails
        """
        if not self._connected or not self._session:
            raise RuntimeError("Not connected to MCP server")

        arguments = arguments or {}

        try:
            logger.info(f"Calling MCP tool: {tool_name}")
            result = await self._session.call_tool(tool_name, arguments)

            # Process the result
            if result.isError:
                error_msg = "Tool execution failed"
                if result.content:
                    for content in result.content:
                        if hasattr(content, 'text'):
                            error_msg = content.text
                            break
                raise ValueError(f"MCP tool error: {error_msg}")

            # Extract content from result
            response_data = {"success": True, "content": []}

            if result.content:
                for content in result.content:
                    if hasattr(content, 'text'):
                        response_data["content"].append({
                            "type": "text",
                            "text": content.text
                        })
                    elif hasattr(content, 'data'):
                        response_data["content"].append({
                            "type": "resource",
                            "data": content.data
                        })

            # For simple text responses, extract directly
            if len(response_data["content"]) == 1 and response_data["content"][0].get("type") == "text":
                text_content = response_data["content"][0]["text"]
                # Try to parse as JSON for structured data
                try:
                    import json
                    return json.loads(text_content)
                except (json.JSONDecodeError, TypeError):
                    return {"data": text_content}

            return response_data

        except Exception as e:
            logger.error(f"MCP tool call failed: {tool_name} - {e}")
            raise

    @property
    def is_connected(self) -> bool:
        """Check if currently connected to the MCP server."""
        return self._connected


class MCPClient:
    """
    High-level MCP client with automatic connection management.

    Provides backward-compatible API while using the new MCP SDK.
    Automatically manages connection lifecycle.
    """

    def __init__(self, config: MCPServerConfig):
        """
        Initialize MCP client.

        Args:
            config: Server configuration
        """
        self.config = config
        self._session: Optional[MCPClientSession] = None
        self._lock = asyncio.Lock()

    async def _ensure_connected(self) -> MCPClientSession:
        """Ensure we have an active connection."""
        async with self._lock:
            if self._session is None or not self._session.is_connected:
                self._session = MCPClientSession(self.config)
                await self._session.connect()
            return self._session

    async def health_check(self) -> bool:
        """
        Check if the MCP server is accessible.

        Returns:
            True if server is healthy, False otherwise
        """
        try:
            session = await self._ensure_connected()
            return await session.health_check()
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
        """
        session = await self._ensure_connected()
        return await session.discover_tools(force_refresh=force_refresh)

    async def get_tool(self, tool_name: str) -> Optional[MCPTool]:
        """
        Get a specific tool by name.

        Args:
            tool_name: Name of the tool

        Returns:
            Tool definition or None if not found
        """
        session = await self._ensure_connected()
        return await session.get_tool(tool_name)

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
        """
        session = await self._ensure_connected()
        return await session.call_tool(tool_name, parameters)

    async def get_tools_for_agent(self) -> List[Dict[str, Any]]:
        """
        Get tools in a format suitable for LangChain agents.

        Returns:
            List of tool definitions for LangChain
        """
        tools = await self.discover_tools()

        langchain_tools = []
        for tool in tools:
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

    async def close(self) -> None:
        """Close the client connection."""
        async with self._lock:
            if self._session:
                await self._session.disconnect()
                self._session = None


class MCPClientManager:
    """
    Manager for multiple MCP client connections.

    Handles creating and caching connections to different MCP servers.
    Supports both STDIO and HTTP transports.
    """

    def __init__(self):
        """Initialize MCP client manager."""
        self._clients: Dict[str, MCPClient] = {}
        self._lock = asyncio.Lock()

    def get_client(self, server_name: str, config: MCPServerConfig) -> MCPClient:
        """
        Get or create an MCP client for a server (synchronous version).

        This method is kept for backward compatibility.
        For async code, prefer get_or_create_client().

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
            # Check if config changed
            existing = self._clients[server_name]
            if self._config_changed(existing.config, config):
                logger.info(f"Updating MCP client config for: {server_name}")
                # Close old client asynchronously in background
                asyncio.create_task(self._close_client_async(existing))
                self._clients[server_name] = MCPClient(config)

        return self._clients[server_name]

    async def get_or_create_client(
        self,
        server_name: str,
        config: MCPServerConfig
    ) -> MCPClient:
        """
        Get or create an MCP client for a server (async version).

        Args:
            server_name: Unique name for the server
            config: Server configuration

        Returns:
            MCP client instance
        """
        async with self._lock:
            if server_name not in self._clients:
                logger.info(f"Creating new MCP client for: {server_name}")
                self._clients[server_name] = MCPClient(config)
            else:
                # Check if config changed
                existing = self._clients[server_name]
                if self._config_changed(existing.config, config):
                    logger.info(f"Updating MCP client config for: {server_name}")
                    await existing.close()
                    self._clients[server_name] = MCPClient(config)

        return self._clients[server_name]

    def _config_changed(self, old: MCPServerConfig, new: MCPServerConfig) -> bool:
        """Check if configuration has changed."""
        if old.transport != new.transport:
            return True
        if old.is_stdio():
            return (old.command != new.command or
                    old.args != new.args or
                    old.env != new.env or
                    old.cwd != new.cwd)
        else:
            return (old.url != new.url or
                    old.headers != new.headers or
                    old.timeout != new.timeout)

    async def _close_client_async(self, client: MCPClient) -> None:
        """Close a client asynchronously."""
        try:
            await client.close()
        except Exception as e:
            logger.error(f"Error closing MCP client: {e}")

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

    async def close_all(self) -> None:
        """Close all client connections."""
        async with self._lock:
            for client in self._clients.values():
                try:
                    await client.close()
                except Exception as e:
                    logger.error(f"Error closing MCP client: {e}")
            self._clients.clear()


# Global MCP client manager instance
mcp_manager = MCPClientManager()


# Re-export models for backward compatibility
__all__ = [
    'MCPClient',
    'MCPClientSession',
    'MCPClientManager',
    'MCPServerConfig',
    'MCPTool',
    'MCPToolParameter',
    'mcp_manager'
]
