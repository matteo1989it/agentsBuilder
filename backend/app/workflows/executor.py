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
            elif node_type == "transform":
                output = await self._execute_transform_node(node_data, execution_state)
            elif node_type == "classify":
                output = await self._execute_classify_node(node_data, execution_state)
            elif node_type == "while":
                output = await self._execute_while_node(node_data, execution_state)
            elif node_type == "userapproval":
                output = await self._execute_userapproval_node(node_data, execution_state)
            elif node_type == "note":
                # Notes are for documentation only, skip execution
                output = "[Note: " + node_data.get("text", "") + "]"
            elif node_type == "end":
                # End node marks workflow completion
                output = "Workflow completed"
            elif node_type == "filesearch":
                output = await self._execute_filesearch_node(node_data, execution_state)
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
        """
        Execute an agent node.

        Supports both simple agents and workflow agents (multi-agent patterns).

        Node data options:
        - agentId: Required - ID of the agent to execute
        - timeout: Optional - execution timeout in seconds
        - streaming: Optional - whether to stream response (default: True)
        - includeIntermediateOutputs: Optional - for workflow agents, include step outputs
        - inputMapping: Optional - YAML-like mapping of workflow vars to agent input
        - outputVariable: Optional - store output in this context variable
        """
        agent_id = node_data.get("agentId")
        if not agent_id:
            raise ValueError("Agent node missing agentId configuration")

        timeout = node_data.get("timeout", 60)
        streaming = node_data.get("streaming", True)
        include_intermediate = node_data.get("includeIntermediateOutputs", False)
        input_mapping = node_data.get("inputMapping", "")
        output_variable = node_data.get("outputVariable", "")

        # Get agent
        agent = await self.db.agents.find_one({"_id": ObjectId(agent_id)})
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        agent_type = agent.get("type", "simple")
        agent_name = agent.get("name", "Unknown Agent")

        logger.info(f"Executing agent node: {agent_name} (type: {agent_type})")

        # Build user message from input mapping or context
        user_message = self._build_agent_input(input_mapping, execution_state)

        # Prepare runtime context with previous outputs
        runtime_context = {
            **execution_state["context"],
            "workflow_outputs": execution_state["outputs"]
        }

        output = ""
        intermediate_outputs = []

        if agent_type == "workflow":
            # Execute workflow agent using workflow engine
            from app.workflows.engine import WorkflowEngine
            from app.agents.events import AgentEventType

            engine = WorkflowEngine(self.db)

            # Use streaming execution to capture intermediate outputs
            async for event in engine.execute_workflow_stream(
                workflow_agent_id=agent_id,
                user_id=user_id or "system",
                user_message=user_message,
                conversation_id=None,
                initial_context=runtime_context
            ):
                if event.type == AgentEventType.CHUNK:
                    output += event.content or ""
                elif event.type == AgentEventType.WORKFLOW_STEP_COMPLETE:
                    if include_intermediate and event.data:
                        step_info = {
                            "step": event.data.get("step"),
                            "agent_id": event.data.get("agent_id"),
                            "agent_name": event.data.get("agent_name"),
                            "output_preview": event.data.get("output_preview", "")
                        }
                        intermediate_outputs.append(step_info)
                elif event.type == AgentEventType.ERROR:
                    error_msg = event.error or (event.data.get("message") if event.data else "Unknown error")
                    raise ValueError(f"Workflow agent error: {error_msg}")

            # Store intermediate outputs if requested
            if include_intermediate and intermediate_outputs:
                execution_state["context"][f"_agent_{agent_id}_steps"] = intermediate_outputs

        else:
            # Execute simple agent using runtime
            from app.agents.runtime import AgentRuntime

            runtime = AgentRuntime(self.db)

            # Execute agent (non-streaming for process workflows)
            output = await runtime.execute_agent(
                agent_id=agent_id,
                user_id=user_id or "system",
                user_message=user_message,
                conversation_id=None,
                conversation_history=[],
                runtime_context=runtime_context,
                streaming=False
            )

        # Store output in variable if specified
        if output_variable:
            execution_state["context"][output_variable] = output

        return output

    def _build_agent_input(
        self,
        input_mapping: str,
        execution_state: Dict[str, Any]
    ) -> str:
        """
        Build agent input message from input mapping.

        Input mapping format (YAML-like):
        message: {{previous_node.output}}
        context: {{workflow.context}}
        user_data: {{trigger.payload}}

        If no mapping, uses user_message from context.
        """
        if not input_mapping or not input_mapping.strip():
            return execution_state["context"].get("user_message", "")

        # Parse input mapping
        parts = []
        for line in input_mapping.strip().split("\n"):
            line = line.strip()
            if not line or ":" not in line:
                continue

            key, value = line.split(":", 1)
            key = key.strip()
            value = value.strip()

            # Interpolate variables in value
            interpolated_value = self._interpolate_variables(value, execution_state["context"])

            # Also check workflow outputs
            if interpolated_value == value and "{{" in value:
                # Try to resolve from outputs
                import re
                pattern = r'\{\{([^}]+)\}\}'
                match = re.search(pattern, value)
                if match:
                    var_path = match.group(1).strip()
                    # Check if referencing a node output
                    if var_path in execution_state["outputs"]:
                        interpolated_value = str(execution_state["outputs"][var_path])
                    elif "." in var_path:
                        # Handle nested paths like previous_node.output
                        first_part = var_path.split(".")[0]
                        if first_part in execution_state["outputs"]:
                            interpolated_value = str(execution_state["outputs"][first_part])

            parts.append(f"{key}: {interpolated_value}")

        if parts:
            return "\n".join(parts)

        # Fallback to user message
        return execution_state["context"].get("user_message", "")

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

        if not server.get("enabled", True):
            raise ValueError(f"MCP server {server['name']} is disabled")

        # Interpolate variables in parameters
        interpolated_params = {}
        for key, value in parameters.items():
            if isinstance(value, str):
                interpolated_params[key] = self._interpolate_variables(
                    value, execution_state["context"]
                )
            else:
                interpolated_params[key] = value

        # Create MCP client and call tool
        from app.mcp.client import MCPClient
        from app.mcp.models import MCPServerConfig
        import json

        # Build config based on transport type
        transport = server.get("transport", "http")
        config_data = {"name": server["name"]}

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

        config = MCPServerConfig(**config_data)
        client = MCPClient(config)

        try:
            logger.info(f"Calling MCP tool: {tool_name} with params: {interpolated_params}")
            result = await client.call_tool(tool_name, interpolated_params)
            await client.close()

            # Format result as string
            if isinstance(result, dict):
                if "result" in result:
                    return str(result["result"])
                elif "data" in result:
                    return str(result["data"])
                else:
                    return json.dumps(result, indent=2)
            else:
                return str(result)

        except Exception as e:
            await client.close()
            logger.error(f"MCP tool {tool_name} failed: {e}")
            raise ValueError(f"MCP tool execution failed: {e}")

    async def _execute_ifelse_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute an if/else conditional node."""
        condition = node_data.get("condition", "")

        if not condition:
            return "[If/Else: no condition configured]"

        # Interpolate variables in condition
        interpolated_condition = self._interpolate_variables(
            condition, execution_state["context"]
        )

        try:
            # Build safe evaluation namespace
            namespace = {
                "context": execution_state["context"],
                "outputs": execution_state["outputs"],
                # Safe built-ins
                "int": int,
                "float": float,
                "str": str,
                "bool": bool,
                "len": len,
                "True": True,
                "False": False,
                "None": None,
            }

            # Evaluate condition
            result = eval(interpolated_condition, {"__builtins__": {}}, namespace)
            result_bool = bool(result)

            logger.info(f"If/Else condition '{condition}' → '{interpolated_condition}' → {result_bool}")

            # Store result for branching logic
            execution_state["context"]["_ifelse_result"] = result_bool

            return f"Condition evaluated: {result_bool}"

        except Exception as e:
            logger.error(f"Failed to evaluate condition '{condition}': {e}")
            # On error, default to True
            execution_state["context"]["_ifelse_result"] = True
            return f"[If/Else error: {e}] - defaulting to true"

    async def _execute_guardrails_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute a guardrails validation node."""
        import re

        rules = node_data.get("rules", [])
        failure_behavior = node_data.get("failureBehavior", "stop")

        if not rules:
            return "[Guardrails: no rules configured - passing]"

        # Get the text to validate (usually last output or user message)
        text_to_validate = execution_state["context"].get("user_message", "")
        if execution_state["outputs"]:
            last_output = list(execution_state["outputs"].values())[-1]
            if last_output:
                text_to_validate = str(last_output)

        failed_rules = []
        passed_rules = []

        for rule in rules:
            rule_type = rule.get("type", "")
            rule_value = rule.get("value", "")
            rule_message = rule.get("message", "Validation failed")

            passed = True

            if rule_type == "contains":
                if rule_value and rule_value.lower() not in text_to_validate.lower():
                    passed = False
            elif rule_type == "not_contains":
                if rule_value and rule_value.lower() in text_to_validate.lower():
                    passed = False
            elif rule_type == "matches_regex":
                try:
                    if not re.search(rule_value, text_to_validate):
                        passed = False
                except re.error:
                    logger.warning(f"Invalid regex pattern: {rule_value}")
            elif rule_type == "min_length":
                try:
                    min_len = int(rule_value)
                    if len(text_to_validate) < min_len:
                        passed = False
                except ValueError:
                    pass
            elif rule_type == "max_length":
                try:
                    max_len = int(rule_value)
                    if len(text_to_validate) > max_len:
                        passed = False
                except ValueError:
                    pass
            elif rule_type == "no_pii":
                # Simple PII detection patterns
                pii_patterns = [
                    r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
                    r'\b\d{16}\b',  # Credit card
                    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
                ]
                for pattern in pii_patterns:
                    if re.search(pattern, text_to_validate):
                        passed = False
                        break
            elif rule_type == "no_profanity":
                # Basic profanity list (extend as needed)
                profanity_words = ["damn", "hell", "crap"]  # Minimal list
                for word in profanity_words:
                    if word.lower() in text_to_validate.lower():
                        passed = False
                        break
            elif rule_type == "safe_content":
                # Check for potentially unsafe patterns
                unsafe_patterns = [
                    r'\b(hack|exploit|attack|malware|virus)\b',
                    r'\b(password|secret|api.?key|token)\s*[:=]\s*\S+',
                ]
                for pattern in unsafe_patterns:
                    if re.search(pattern, text_to_validate, re.IGNORECASE):
                        passed = False
                        break

            if passed:
                passed_rules.append(rule_type)
            else:
                failed_rules.append({"type": rule_type, "message": rule_message})

        # Handle results
        if failed_rules:
            execution_state["context"]["_guardrails_passed"] = False
            execution_state["context"]["_guardrails_failures"] = failed_rules

            if failure_behavior == "stop":
                raise ValueError(f"Guardrails failed: {failed_rules[0]['message']}")
            elif failure_behavior == "continue":
                return f"Guardrails warning: {len(failed_rules)} rule(s) failed - {failed_rules[0]['message']}"
            else:
                return f"Guardrails: {len(failed_rules)} rule(s) failed"
        else:
            execution_state["context"]["_guardrails_passed"] = True
            return f"Guardrails: All {len(passed_rules)} rule(s) passed"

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

        # Interpolate variables in value
        interpolated_value = self._interpolate_variables(value, execution_state["context"])

        # Set variable in execution context
        execution_state["context"][variable_name] = interpolated_value
        logger.info(f"Set {variable_name} = {interpolated_value}")

        return f"Set {variable_name} = {interpolated_value}"

    async def _execute_transform_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute a transform node."""
        import json

        input_variable = node_data.get("inputVariable", "")
        transformation = node_data.get("transformation", "")
        output_variable = node_data.get("outputVariable", "")

        if not transformation:
            return "[Transform: no transformation configured]"

        # Get input value
        input_value = execution_state["context"].get(input_variable, "")

        # Interpolate transformation expression
        interpolated_transform = self._interpolate_variables(
            transformation, execution_state["context"]
        )

        try:
            # Build safe evaluation namespace
            namespace = {
                "input": input_value,
                "context": execution_state["context"],
                "outputs": execution_state["outputs"],
                # Safe built-ins
                "int": int,
                "float": float,
                "str": str,
                "bool": bool,
                "len": len,
                "list": list,
                "dict": dict,
                "json": json,
                "upper": lambda x: str(x).upper(),
                "lower": lambda x: str(x).lower(),
                "strip": lambda x: str(x).strip(),
                "split": lambda x, sep=None: str(x).split(sep),
            }

            result = eval(interpolated_transform, {"__builtins__": {}}, namespace)

            # Store result
            if output_variable:
                execution_state["context"][output_variable] = result

            return f"Transform result: {result}"

        except Exception as e:
            logger.error(f"Transform failed: {e}")
            return f"[Transform error: {e}]"

    async def _execute_classify_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute a classify node (using simple keyword matching)."""
        input_variable = node_data.get("inputVariable", "")
        categories_str = node_data.get("categories", "")
        output_variable = node_data.get("outputVariable", "")

        if not categories_str:
            return "[Classify: no categories configured]"

        # Parse categories
        categories = [c.strip() for c in categories_str.split(",") if c.strip()]

        # Get input text
        input_text = str(execution_state["context"].get(input_variable, "")).lower()

        # Simple keyword-based classification
        matched_category = None
        for category in categories:
            if category.lower() in input_text:
                matched_category = category
                break

        # Default to first category if no match
        if not matched_category and categories:
            matched_category = categories[0]

        # Store result
        if output_variable and matched_category:
            execution_state["context"][output_variable] = matched_category

        return f"Classified as: {matched_category}"

    async def _execute_while_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute a while loop node (evaluates condition only)."""
        condition = node_data.get("condition", "")
        max_iterations = node_data.get("maxIterations", 100)
        loop_variable = node_data.get("loopVariable", "context.loop_count")

        # Initialize loop counter
        loop_count = execution_state["context"].get("_loop_count", 0)

        if loop_count >= max_iterations:
            execution_state["context"]["_while_continue"] = False
            return f"While loop: max iterations ({max_iterations}) reached"

        # Interpolate and evaluate condition
        interpolated_condition = self._interpolate_variables(
            condition, execution_state["context"]
        )

        try:
            namespace = {
                "context": execution_state["context"],
                "outputs": execution_state["outputs"],
                "int": int,
                "float": float,
                "str": str,
                "bool": bool,
                "len": len,
                "True": True,
                "False": False,
            }

            result = bool(eval(interpolated_condition, {"__builtins__": {}}, namespace))

            execution_state["context"]["_while_continue"] = result
            execution_state["context"]["_loop_count"] = loop_count + 1

            # Store in loop variable if specified
            if loop_variable:
                parts = loop_variable.split(".", 1)
                if len(parts) == 2 and parts[0] == "context":
                    execution_state["context"][parts[1]] = loop_count

            return f"While condition: {result} (iteration {loop_count + 1})"

        except Exception as e:
            logger.error(f"While condition evaluation failed: {e}")
            execution_state["context"]["_while_continue"] = False
            return f"[While error: {e}]"

    async def _execute_userapproval_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute a user approval node (placeholder for async approval)."""
        message = node_data.get("message", "Approval required")

        # Interpolate message
        interpolated_message = self._interpolate_variables(
            message, execution_state["context"]
        )

        # For now, auto-approve (real implementation needs async approval workflow)
        execution_state["context"]["_approval_pending"] = True
        execution_state["context"]["_approval_message"] = interpolated_message

        logger.warning(f"User approval requested: {interpolated_message}")

        # In a real implementation, this would:
        # 1. Pause workflow execution
        # 2. Send notification to user
        # 3. Wait for approval/rejection
        # 4. Resume workflow based on response

        return f"[User Approval Requested: {interpolated_message}] - auto-approved for testing"

    async def _execute_filesearch_node(
        self,
        node_data: Dict[str, Any],
        execution_state: Dict[str, Any]
    ) -> str:
        """Execute a file search node using RAG."""
        from app.rag.service import get_rag_service

        agent_id = node_data.get("agentId", "")
        query = node_data.get("query", "")
        top_k = node_data.get("topK", 5)
        score_threshold = node_data.get("scoreThreshold", 0.3)
        output_variable = node_data.get("outputVariable", "")
        document_ids = node_data.get("documentIds", [])

        if not query:
            # If no query specified, use the user message
            query = execution_state["context"].get("user_message", "")

        if not query:
            return "[FileSearch: no query provided]"

        # Interpolate variables in query
        interpolated_query = self._interpolate_variables(query, execution_state["context"])

        logger.info(f"FileSearch: query='{interpolated_query}', agent_id={agent_id}, top_k={top_k}")

        try:
            rag_service = get_rag_service()

            # Retrieve relevant context
            results = await rag_service.retrieve_context(
                query=interpolated_query,
                agent_id=agent_id if agent_id else None,
                document_ids=document_ids if document_ids else None,
                top_k=top_k,
                score_threshold=score_threshold
            )

            if not results:
                logger.info("FileSearch: no relevant documents found")
                if output_variable:
                    execution_state["context"][output_variable] = ""
                return "[FileSearch: no relevant documents found]"

            # Format results as context
            formatted_context = rag_service.format_context(results)

            # Store in output variable if specified
            if output_variable:
                execution_state["context"][output_variable] = formatted_context

            # Also store individual results for more granular access
            execution_state["context"]["_filesearch_results"] = [
                {
                    "text": r.text,
                    "score": r.score,
                    "document_id": r.document_id,
                    "chunk_index": r.chunk_index
                }
                for r in results
            ]

            return f"FileSearch: found {len(results)} relevant chunk(s)\n\n{formatted_context}"

        except Exception as e:
            logger.error(f"FileSearch failed: {e}", exc_info=True)
            return f"[FileSearch error: {e}]"

    def _interpolate_variables(self, text: str, context: Dict[str, Any]) -> str:
        """
        Interpolate {{variable}} placeholders in text.

        Args:
            text: Text with variable placeholders
            context: Context dictionary with variable values

        Returns:
            Text with variables replaced
        """
        import re

        def replace_var(match):
            var_path = match.group(1).strip()

            # Handle nested paths like context.user.name
            parts = var_path.split(".")
            value = context

            for part in parts:
                if isinstance(value, dict):
                    value = value.get(part, "")
                else:
                    value = ""
                    break

            return str(value) if value is not None else ""

        # Replace {{variable}} patterns
        pattern = r'\{\{([^}]+)\}\}'
        return re.sub(pattern, replace_var, str(text))
