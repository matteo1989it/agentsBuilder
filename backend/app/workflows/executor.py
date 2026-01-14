"""
Workflow executor for React Flow-based workflows.

Executes workflows defined in the visual workflow builder.
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

logger = logging.getLogger(__name__)


class WorkflowExecutor:
    """
    Executes React Flow-based workflows.

    Processes the visual workflow graph and executes nodes in order.
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        """Initialize workflow executor."""
        self.db = db

    async def execute(
        self,
        workflow: Dict[str, Any],
        message: str,
        context: Dict[str, Any],
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute a workflow.

        Args:
            workflow: Workflow document from database
            message: User message to process
            context: Initial context variables
            user_id: User ID executing the workflow

        Returns:
            Execution result with status, steps, and output
        """
        nodes = workflow.get("nodes", [])
        edges = workflow.get("edges", [])

        logger.info(f"Executing workflow: {workflow['name']} ({len(nodes)} nodes)")

        # Build execution graph
        execution_order = self._build_execution_order(nodes, edges)
        logger.debug(f"Execution order: {[n['id'] for n in execution_order]}")

        # Initialize execution state
        execution_state = {
            "context": {**context, "user_message": message},
            "outputs": {},
            "steps": []
        }

        # Execute nodes in order
        for node in execution_order:
            step_result = await self._execute_node(
                node,
                execution_state,
                workflow,
                user_id
            )
            execution_state["steps"].append(step_result)

            # Stop on error if node failed
            if step_result["status"] == "error":
                logger.error(f"Node {node['id']} failed: {step_result.get('error')}")
                # Continue execution for now, but mark in step
                # Could add "stop_on_error" flag in the future

        # Determine final status
        error_steps = [s for s in execution_state["steps"] if s["status"] == "error"]
        final_status = "failed" if error_steps else "completed"

        # Get final output (last successful step output)
        final_output = None
        for step in reversed(execution_state["steps"]):
            if step.get("output"):
                final_output = step["output"]
                break

        return {
            "status": final_status,
            "steps": execution_state["steps"],
            "final_output": final_output,
            "error": error_steps[0].get("error") if error_steps else None
        }

    def _build_execution_order(
        self,
        nodes: List[Dict[str, Any]],
        edges: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Build execution order from workflow graph.

        Uses topological sort starting from start node.
        For now, follows first path only (no branching support yet).
        """
        # Find start node
        start_nodes = [n for n in nodes if n["type"] == "start"]
        if not start_nodes:
            raise ValueError("No start node found")

        start_node = start_nodes[0]

        # Build adjacency list
        adj_list = {}
        for edge in edges:
            source = edge["source"]
            target = edge["target"]
            if source not in adj_list:
                adj_list[source] = []
            adj_list[source].append(target)

        # Simple depth-first traversal (no branching yet)
        execution_order = []
        visited = set()

        def visit(node_id: str):
            if node_id in visited:
                return
            visited.add(node_id)

            # Find node
            node = next((n for n in nodes if n["id"] == node_id), None)
            if node and node["type"] != "start":
                execution_order.append(node)

            # Visit children
            for child_id in adj_list.get(node_id, []):
                visit(child_id)

        visit(start_node["id"])

        return execution_order

    async def _execute_node(
        self,
        node: Dict[str, Any],
        execution_state: Dict[str, Any],
        workflow: Dict[str, Any],
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute a single workflow node.

        Args:
            node: Node to execute
            execution_state: Current execution state
            workflow: Full workflow definition
            user_id: User ID

        Returns:
            Step execution result
        """
        node_type = node["type"]
        node_id = node["id"]
        node_data = node.get("data", {})

        started_at = datetime.utcnow()

        logger.info(f"Executing node: {node_id} (type: {node_type})")

        try:
            # Execute based on node type
            if node_type == "agent":
                output = await self._execute_agent_node(node_data, execution_state, user_id)
            elif node_type == "mcp":
                output = await self._execute_mcp_node(node_data, execution_state)
            elif node_type == "ifelse":
                output = await self._execute_ifelse_node(node_data, execution_state)
            elif node_type == "guardrails":
                output = await self._execute_guardrails_node(node_data, execution_state)
            elif node_type == "setstate":
                output = await self._execute_setstate_node(node_data, execution_state)
            elif node_type == "note":
                # Notes are for documentation only, skip execution
                output = "[Note: " + node_data.get("text", "") + "]"
            else:
                # Unsupported node type, log but continue
                output = f"[Skipped: {node_type} node not yet implemented]"

            completed_at = datetime.utcnow()
            duration_ms = int((completed_at - started_at).total_seconds() * 1000)

            # Store output in execution state
            execution_state["outputs"][node_id] = output

            return {
                "node_id": node_id,
                "node_type": node_type,
                "status": "success",
                "output": output,
                "error": None,
                "started_at": started_at,
                "completed_at": completed_at,
                "duration_ms": duration_ms
            }

        except Exception as e:
            logger.error(f"Error executing node {node_id}: {e}", exc_info=True)
            completed_at = datetime.utcnow()
            duration_ms = int((completed_at - started_at).total_seconds() * 1000)

            return {
                "node_id": node_id,
                "node_type": node_type,
                "status": "error",
                "output": None,
                "error": str(e),
                "started_at": started_at,
                "completed_at": completed_at,
                "duration_ms": duration_ms
            }

    async def _execute_agent_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any],
        user_id: Optional[str] = None
    ) -> str:
        """Execute an agent node."""
        agent_id = node_data.get("agentId")
        if not agent_id:
            raise ValueError("Agent node missing agentId configuration")

        # Get agent
        agent = await self.db.agents.find_one({"_id": ObjectId(agent_id)})
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        # Use the agent runtime to execute
        from app.agents.runtime import AgentRuntime

        runtime = AgentRuntime(self.db)

        # Get user message from context
        user_message = execution_state["context"].get("user_message", "")

        # Execute agent
        output = await runtime.execute_agent(
            agent_id=agent_id,
            user_id=user_id or "system",
            user_message=user_message,
            conversation_id=None,  # Create new conversation
            conversation_history=[],
            runtime_context=execution_state["context"]
        )

        return output

    async def _execute_mcp_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute an MCP tool node."""
        server_id = node_data.get("serverId")
        tool_name = node_data.get("toolName")
        parameters = node_data.get("parameters", {})

        if not server_id or not tool_name:
            raise ValueError("MCP node missing serverId or toolName configuration")

        # Get MCP server
        server = await self.db.mcp_servers.find_one({"_id": ObjectId(server_id)})
        if not server:
            raise ValueError(f"MCP server {server_id} not found")

        # TODO: Call MCP server tool
        # For now, return placeholder
        logger.warning(f"MCP tool execution not yet implemented: {tool_name}")
        return f"[MCP Tool: {tool_name} - not yet implemented]"

    async def _execute_ifelse_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute an if/else conditional node."""
        condition = node_data.get("condition", "")

        if not condition:
            return "[If/Else: no condition configured]"

        # TODO: Evaluate condition with variable interpolation
        # For now, return placeholder
        logger.warning(f"If/Else evaluation not yet implemented: {condition}")
        return f"[If/Else: {condition} - evaluation not yet implemented]"

    async def _execute_guardrails_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute a guardrails validation node."""
        rules = node_data.get("rules", [])

        if not rules:
            return "[Guardrails: no rules configured]"

        # TODO: Execute validation rules
        # For now, return placeholder
        logger.warning(f"Guardrails validation not yet implemented")
        return f"[Guardrails: {len(rules)} rules - validation not yet implemented]"

    async def _execute_setstate_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute a set state node."""
        variable_name = node_data.get("variableName", "")
        value = node_data.get("value", "")

        if not variable_name:
            return "[SetState: no variable name configured]"

        # Set variable in execution context
        execution_state["context"][variable_name] = value
        logger.info(f"Set {variable_name} = {value}")

        return f"Set {variable_name} = {value}"
