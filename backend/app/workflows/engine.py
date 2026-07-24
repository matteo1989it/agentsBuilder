"""
Workflow execution engine.

Orchestrates multi-agent workflows with:
- Conditional branching and state management
- Multi-provider model routing (different models for different steps)
- Tool-augmented workflow nodes
- LiteLLM integration for optimized execution
- Fast-agent patterns (Chain, Parallel, Router, Orchestrator, etc.)
"""
import logging
import re
import json
from typing import Dict, Any, Optional, List, AsyncIterator
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.agents.runtime import AgentRuntime
from app.agents.events import AgentEvent, AgentEventType
from app.variables.service import VariableService
from app.variables.types import VariableScope
from app.config import settings

logger = logging.getLogger(__name__)


class WorkflowState:
    """
    Manages state during workflow execution.

    State includes:
    - Context variables (runtime state)
    - Step outputs
    - Execution history
    """

    def __init__(self):
        self.context: Dict[str, Any] = {}
        self.step_outputs: Dict[str, str] = {}  # step_id -> output
        self.execution_history: List[Dict[str, Any]] = []

    def set_context_variable(self, key: str, value: Any):
        """Set a context variable."""
        self.context[key] = value
        logger.debug(f"Set context variable: {key} = {value}")

    def get_context_variable(self, key: str, default: Any = None) -> Any:
        """Get a context variable."""
        return self.context.get(key, default)

    def set_step_output(self, step_id: str, output: str):
        """Store output from a workflow step."""
        self.step_outputs[step_id] = output
        logger.debug(f"Stored output for step {step_id}: {len(output)} chars")

    def get_step_output(self, step_id: str) -> Optional[str]:
        """Get output from a previous step."""
        return self.step_outputs.get(step_id)

    def add_execution_record(self, step_id: str, agent_id: str, status: str,
                            condition: Optional[str] = None, skipped: bool = False,
                            error: Optional[str] = None):
        """Record step execution details."""
        record = {
            "step_id": step_id,
            "agent_id": agent_id,
            "timestamp": datetime.utcnow(),
            "status": status,
            "condition": condition,
            "skipped": skipped,
            "error": error
        }
        self.execution_history.append(record)

    def to_dict(self) -> Dict[str, Any]:
        """Export state as dictionary."""
        return {
            "context": self.context,
            "step_outputs": self.step_outputs,
            "execution_history": self.execution_history
        }


class WorkflowEngine:
    """
    Executes multi-agent workflows with conditional branching.

    Features:
    - Sequential step execution (legacy format)
    - Fast-agent patterns (Chain, Parallel, Router, Orchestrator, etc.)
    - Conditional branching (Python expressions)
    - Variable extraction from step outputs
    - State management across steps
    - Error handling with graceful degradation
    """

    def __init__(self, db: AsyncIOMotorDatabase):
        """
        Initialize workflow engine.

        Args:
            db: MongoDB database instance
        """
        self.db = db
        self.runtime = AgentRuntime(db)
        self.variable_service = VariableService(db)
        self._workflow_executor = None  # Lazy initialization

    def _get_workflow_executor(self):
        """Get or create WorkflowExecutor for fast-agent patterns."""
        if self._workflow_executor is None:
            from app.agents.workflow_executor import WorkflowExecutor
            self._workflow_executor = WorkflowExecutor(self.db, self.runtime)
        return self._workflow_executor

    async def execute_workflow(
        self,
        workflow_agent_id: str,
        user_id: str,
        user_message: str,
        conversation_id: str,
        conversation_history: List[Any],
        initial_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Execute a multi-agent workflow.

        Supports two workflow formats:
        1. Legacy format: "workflow" array with sequential steps
        2. Fast-agent format: "workflow_config" with pattern-based execution

        Args:
            workflow_agent_id: ID of workflow-type agent
            user_id: User ID
            user_message: Initial user message
            conversation_id: Conversation ID
            conversation_history: Conversation history
            initial_context: Initial context variables

        Returns:
            Final workflow output (combined from all steps)

        Raises:
            ValueError: If workflow validation fails
            Exception: If workflow execution fails
        """
        # Get workflow agent
        agent = await self.db.agents.find_one({"_id": ObjectId(workflow_agent_id)})
        if not agent:
            raise ValueError(f"Workflow agent {workflow_agent_id} not found")

        if agent.get("type") != "workflow":
            raise ValueError(f"Agent {workflow_agent_id} is not a workflow agent")

        # Check for new fast-agent workflow_config format
        workflow_config = agent.get("workflow_config")
        if workflow_config and workflow_config.get("pattern"):
            logger.info(f"Using fast-agent pattern: {workflow_config.get('pattern')}")
            return await self._execute_fast_agent_workflow(
                agent, user_message, user_id, conversation_id, initial_context
            )

        # Legacy format: sequential workflow steps
        workflow_steps = agent.get("workflow", [])
        if not workflow_steps:
            raise ValueError(f"Workflow agent {workflow_agent_id} has no workflow steps")

        logger.info(f"Starting workflow execution: {agent['name']} ({len(workflow_steps)} steps)")

        # Initialize workflow state
        state = WorkflowState()
        if initial_context:
            for key, value in initial_context.items():
                state.set_context_variable(key, value)

        # Add user message to context
        state.set_context_variable("user_message", user_message)

        # Build variable context for condition evaluation
        org_id = str(agent["org_id"])
        variable_context = await self.variable_service.build_context(
            org_id=org_id,
            agent_id=workflow_agent_id,
            user_id=user_id,
            conversation_id=conversation_id,
            runtime_context=state.context
        )

        # Execute workflow steps
        step_outputs = []

        for idx, step in enumerate(workflow_steps):
            step_id = step.get("id", f"step_{idx}")
            step_agent_id = step.get("agent_id")
            condition = step.get("condition")
            output_variables = step.get("output_variables", {})

            logger.info(f"Processing workflow step: {step_id} (agent: {step_agent_id})")

            # Evaluate condition (if present)
            if condition:
                should_execute = await self._evaluate_condition(
                    condition,
                    variable_context,
                    state
                )

                if not should_execute:
                    logger.info(f"Skipping step {step_id}: condition not met ({condition})")
                    state.add_execution_record(
                        step_id=step_id,
                        agent_id=step_agent_id,
                        status="skipped",
                        condition=condition,
                        skipped=True
                    )
                    continue

            # Execute step
            try:
                logger.info(f"Executing step {step_id}")

                # Update variable context with current state
                variable_context.context = state.context

                # Execute agent for this step
                step_output = await self.runtime.execute_agent(
                    agent_id=step_agent_id,
                    user_id=user_id,
                    user_message=user_message,
                    conversation_id=conversation_id,
                    conversation_history=conversation_history,
                    runtime_context=state.context,
                    streaming=False  # Workflow steps don't stream
                )

                # Store step output
                state.set_step_output(step_id, step_output)
                step_outputs.append(step_output)

                # Extract output variables
                if output_variables:
                    await self._extract_output_variables(
                        step_output,
                        output_variables,
                        state,
                        conversation_id
                    )

                # Update variable context
                variable_context = await self.variable_service.build_context(
                    org_id=org_id,
                    agent_id=workflow_agent_id,
                    user_id=user_id,
                    conversation_id=conversation_id,
                    runtime_context=state.context
                )

                state.add_execution_record(
                    step_id=step_id,
                    agent_id=step_agent_id,
                    status="completed",
                    condition=condition
                )

                logger.info(f"Step {step_id} completed successfully")

            except Exception as e:
                logger.error(f"Step {step_id} failed: {e}", exc_info=True)
                state.add_execution_record(
                    step_id=step_id,
                    agent_id=step_agent_id,
                    status="failed",
                    condition=condition,
                    error=str(e)
                )

                # Decide whether to continue or fail workflow
                # For now, we fail the entire workflow on step failure
                raise Exception(f"Workflow step {step_id} failed: {e}")

        # Combine outputs
        if step_outputs:
            final_output = self._combine_outputs(step_outputs, agent.get("name", "Workflow"))
        else:
            final_output = "Workflow completed but no steps produced output."

        logger.info(f"Workflow execution completed: {len(step_outputs)} steps executed")

        return final_output

    async def _execute_fast_agent_workflow(
        self,
        agent: Dict[str, Any],
        user_message: str,
        user_id: str,
        conversation_id: Optional[str] = None,
        initial_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Execute a workflow using fast-agent patterns.

        Delegates to WorkflowExecutor for pattern-based execution and
        collects streamed events into a final output.

        Args:
            agent: Workflow agent document
            user_message: User's message
            user_id: User ID
            conversation_id: Optional conversation ID
            initial_context: Optional initial context

        Returns:
            Final workflow output as string
        """
        executor = self._get_workflow_executor()

        # Collect output from streamed events
        output_chunks = []
        workflow_info = {}

        async for event in executor.execute(
            workflow_agent=agent,
            input_message=user_message,
            user_id=user_id,
            conversation_id=conversation_id,
            context=initial_context
        ):
            if event.type == AgentEventType.CHUNK:
                output_chunks.append(event.content or "")
            elif event.type == AgentEventType.WORKFLOW_START:
                workflow_info["pattern"] = event.data.get("pattern") if event.data else None
                logger.info(f"Fast-agent workflow started: {event.data}")
            elif event.type == AgentEventType.WORKFLOW_COMPLETE:
                logger.info(f"Fast-agent workflow completed: {event.data}")
            elif event.type == AgentEventType.WORKFLOW_STEP_START:
                logger.info(f"Workflow step started: {event.data}")
            elif event.type == AgentEventType.WORKFLOW_STEP_COMPLETE:
                logger.info(f"Workflow step completed: {event.data}")
            elif event.type == AgentEventType.ERROR:
                error_msg = event.error or (event.data.get("message") if event.data else "Unknown error")
                raise Exception(f"Workflow error: {error_msg}")

        # Combine output
        final_output = "".join(output_chunks)

        if not final_output:
            final_output = "Workflow completed but produced no output."

        return final_output

    async def execute_workflow_stream(
        self,
        workflow_agent_id: str,
        user_id: str,
        user_message: str,
        conversation_id: Optional[str] = None,
        initial_context: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute a workflow with streaming events.

        Supports both legacy and fast-agent workflow formats.
        Yields AgentEvent objects for real-time UI updates.

        Args:
            workflow_agent_id: ID of workflow-type agent
            user_id: User ID
            user_message: User's message
            conversation_id: Optional conversation ID
            initial_context: Optional initial context

        Yields:
            AgentEvent objects
        """
        # Get workflow agent
        agent = await self.db.agents.find_one({"_id": ObjectId(workflow_agent_id)})
        if not agent:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                error=f"Workflow agent {workflow_agent_id} not found"
            )
            return

        if agent.get("type") != "workflow":
            yield AgentEvent(
                type=AgentEventType.ERROR,
                error=f"Agent {workflow_agent_id} is not a workflow agent"
            )
            return

        # Check for fast-agent workflow_config format
        workflow_config = agent.get("workflow_config")
        if workflow_config and workflow_config.get("pattern"):
            executor = self._get_workflow_executor()
            async for event in executor.execute(
                workflow_agent=agent,
                input_message=user_message,
                user_id=user_id,
                conversation_id=conversation_id,
                context=initial_context
            ):
                yield event
        else:
            # Legacy format - execute and yield as single chunk
            try:
                result = await self.execute_workflow(
                    workflow_agent_id=workflow_agent_id,
                    user_id=user_id,
                    user_message=user_message,
                    conversation_id=conversation_id or "",
                    conversation_history=[],
                    initial_context=initial_context
                )
                yield AgentEvent.chunk(result)
            except Exception as e:
                yield AgentEvent.error(str(e))

    async def _evaluate_condition(
        self,
        condition: str,
        variable_context: Any,
        state: WorkflowState
    ) -> bool:
        """
        Evaluate a workflow condition.

        Conditions are Python expressions that can reference:
        - Variables via {{variable_name}} syntax
        - Context variables via context.variable_name

        Args:
            condition: Condition expression
            variable_context: Variable context
            state: Workflow state

        Returns:
            True if condition met, False otherwise
        """
        try:
            # Interpolate variables in condition
            from app.variables.interpolation import VariableInterpolator
            interpolator = VariableInterpolator()
            interpolated = interpolator.interpolate(condition, variable_context)

            # Build evaluation namespace
            namespace = {
                "context": state.context,
                "state": state,
                # Safe built-ins
                "int": int,
                "float": float,
                "str": str,
                "bool": bool,
                "len": len,
            }

            # Evaluate condition
            result = eval(interpolated, {"__builtins__": {}}, namespace)

            logger.debug(f"Condition '{condition}' → '{interpolated}' → {result}")

            return bool(result)

        except Exception as e:
            logger.error(f"Failed to evaluate condition '{condition}': {e}")
            # On error, default to True (execute step)
            return True

    async def _extract_output_variables(
        self,
        step_output: str,
        output_variables: Dict[str, str],
        state: WorkflowState,
        conversation_id: str
    ):
        """
        Extract variables from step output.

        output_variables format:
        {
            "variable_name": "scope.key"
            # e.g., "engagement_rate": "context.engagement"
            # e.g., "recommendations": "session.recommendations"
        }

        Args:
            step_output: Output from step execution
            output_variables: Variable extraction mapping
            state: Workflow state
            conversation_id: Conversation ID for session variables
        """
        for var_name, target_path in output_variables.items():
            # Try to extract variable value from output
            # For now, we'll use simple regex patterns
            # In production, you might use LLM-based extraction

            value = await self._extract_value_from_output(step_output, var_name)

            if value is not None:
                # Parse target path (e.g., "context.engagement")
                parts = target_path.split(".", 1)
                if len(parts) == 2:
                    scope_str, key = parts

                    if scope_str == "context":
                        # Store in workflow context
                        state.set_context_variable(key, value)
                        logger.info(f"Extracted {var_name} → context.{key} = {value}")

                    elif scope_str == "session":
                        # Store in session variables
                        try:
                            await self.variable_service.update_variables(
                                VariableScope.SESSION,
                                conversation_id,
                                {key: value},
                                merge=True
                            )
                            logger.info(f"Extracted {var_name} → session.{key} = {value}")
                        except Exception as e:
                            logger.error(f"Failed to store session variable: {e}")
                    else:
                        logger.warning(f"Unsupported variable scope: {scope_str}")
                else:
                    logger.warning(f"Invalid target path format: {target_path}")
            else:
                logger.warning(f"Could not extract variable '{var_name}' from output")

    async def _extract_value_from_output(self, output: str, var_name: str) -> Optional[Any]:
        """
        Extract a variable value from step output.

        Uses pattern matching to find values:
        - "variable_name: value"
        - "variable_name = value"
        - JSON-like structures

        Args:
            output: Step output text
            var_name: Variable name to extract

        Returns:
            Extracted value or None
        """
        # Pattern 1: "var_name: value" or "var_name = value"
        patterns = [
            rf"{var_name}:\s*([^\n]+)",
            rf"{var_name}\s*=\s*([^\n]+)",
            rf"{var_name}\s*is\s*([^\n]+)"
        ]

        for pattern in patterns:
            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                value = match.group(1).strip()

                # Try to parse as number
                try:
                    if "." in value:
                        return float(value)
                    else:
                        return int(value)
                except ValueError:
                    # Return as string
                    return value

        # Pattern 2: Look for quoted values
        pattern = rf'"{var_name}":\s*"([^"]+)"'
        match = re.search(pattern, output)
        if match:
            return match.group(1)

        # Pattern 3: Look for numbers following the variable name
        pattern = rf"{var_name}[^\d]*([\d.]+)"
        match = re.search(pattern, output, re.IGNORECASE)
        if match:
            try:
                num_str = match.group(1)
                if "." in num_str:
                    return float(num_str)
                else:
                    return int(num_str)
            except ValueError:
                pass

        return None

    def _combine_outputs(self, step_outputs: List[str], workflow_name: str) -> str:
        """
        Combine outputs from multiple workflow steps.

        Args:
            step_outputs: List of outputs from each step
            workflow_name: Name of workflow

        Returns:
            Combined output text
        """
        if len(step_outputs) == 1:
            return step_outputs[0]

        # Combine with separators
        combined = f"**{workflow_name} Results**\n\n"

        for idx, output in enumerate(step_outputs, 1):
            combined += f"**Step {idx}:**\n{output}\n\n"

        return combined.strip()

    # =========================================================================
    # Multi-Provider Workflow Execution
    # =========================================================================

    async def execute_multi_provider_workflow(
        self,
        workflow_config: Dict[str, Any],
        user_message: str,
        user_id: str,
        org_id: str,
        conversation_id: Optional[str] = None,
        initial_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Execute a multi-provider workflow where each step can use a different model.

        This enables optimization patterns like:
        - Use GPT-4 for complex planning/reasoning steps
        - Use Claude Haiku for fast execution/summarization
        - Use specialized models for specific tasks

        Args:
            workflow_config: Workflow configuration with steps
            user_message: User's initial message
            user_id: User ID
            org_id: Organization ID
            conversation_id: Optional conversation ID
            initial_context: Initial context variables

        Returns:
            Final workflow output

        Example workflow_config:
        {
            "name": "Research and Summarize",
            "steps": [
                {
                    "id": "plan",
                    "name": "Planning",
                    "provider": "openai",
                    "model": "gpt-4-turbo",
                    "system_prompt": "You are a research planner...",
                    "output_to_context": "research_plan"
                },
                {
                    "id": "execute",
                    "name": "Execution",
                    "provider": "anthropic",
                    "model": "claude-3-haiku-20240307",
                    "system_prompt": "Execute the research plan: {{context.research_plan}}",
                    "tools": ["web_search", "document_lookup"],
                    "output_to_context": "research_results"
                },
                {
                    "id": "summarize",
                    "name": "Summary",
                    "provider": "anthropic",
                    "model": "claude-3-haiku-20240307",
                    "system_prompt": "Summarize these findings: {{context.research_results}}"
                }
            ]
        }
        """
        if not settings.USE_LITELLM:
            raise ValueError("Multi-provider workflows require LiteLLM to be enabled")

        from app.agents.litellm_providers import chat_completion
        from app.variables.interpolation import VariableInterpolator
        from app.services.provider_credentials import get_provider_credentials

        interpolator = VariableInterpolator()

        # Initialize state
        state = WorkflowState()
        if initial_context:
            for key, value in initial_context.items():
                state.set_context_variable(key, value)
        state.set_context_variable("user_message", user_message)

        # Get credentials
        credentials = await get_provider_credentials(self.db, org_id)

        workflow_name = workflow_config.get("name", "Multi-Provider Workflow")
        steps = workflow_config.get("steps", [])

        logger.info(f"Starting multi-provider workflow: {workflow_name} ({len(steps)} steps)")

        step_outputs = []

        for idx, step in enumerate(steps):
            step_id = step.get("id", f"step_{idx}")
            step_name = step.get("name", f"Step {idx + 1}")
            provider = step.get("provider", "openai")
            model = step.get("model", "gpt-4-turbo")
            system_prompt_template = step.get("system_prompt", "You are a helpful assistant.")
            output_to_context = step.get("output_to_context")
            condition = step.get("condition")
            temperature = step.get("temperature", 0.7)
            max_tokens = step.get("max_tokens")

            logger.info(f"Processing step {step_id} ({step_name}): {provider}/{model}")

            # Evaluate condition if present
            if condition:
                should_execute = await self._evaluate_condition(
                    condition,
                    {"context": state.context},
                    state
                )
                if not should_execute:
                    logger.info(f"Skipping step {step_id}: condition not met")
                    state.add_execution_record(
                        step_id=step_id,
                        agent_id=f"{provider}/{model}",
                        status="skipped",
                        condition=condition,
                        skipped=True
                    )
                    continue

            try:
                # Interpolate system prompt with current context
                context_for_interpolation = {
                    "context": state.context,
                    "system": {"current_date": datetime.utcnow().strftime("%Y-%m-%d")}
                }
                system_prompt = interpolator.interpolate(
                    system_prompt_template,
                    context_for_interpolation,
                    strict=False
                )

                # Build messages
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ]

                # If we have previous step outputs, include them as context
                if step_outputs:
                    context_message = "Previous step outputs:\n" + "\n---\n".join(step_outputs[-3:])
                    messages.insert(1, {"role": "assistant", "content": context_message})

                # Get provider credentials
                provider_creds = credentials.get(provider)

                # Build usage context
                usage_context = {
                    "org_id": org_id,
                    "user_id": user_id,
                    "workflow_id": workflow_config.get("id"),
                    "usage_type": "workflow"
                }

                # Handle tools if specified
                tools_config = step.get("tools", [])
                tools = None
                if tools_config:
                    tools = await self._get_tools_for_step(tools_config, org_id)

                # Execute step with LiteLLM
                response = await chat_completion(
                    provider=provider,
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    tools=tools,
                    credentials=provider_creds,
                    usage_context=usage_context
                )

                step_output = response.choices[0].message.content or ""

                # Handle tool calls if present
                if hasattr(response.choices[0].message, 'tool_calls') and response.choices[0].message.tool_calls:
                    tool_results = await self._execute_step_tools(
                        response.choices[0].message.tool_calls,
                        tools_config,
                        org_id
                    )
                    # Append tool results to output
                    step_output += f"\n\nTool Results:\n{json.dumps(tool_results, indent=2)}"

                # Store output
                state.set_step_output(step_id, step_output)
                step_outputs.append(f"**{step_name}:**\n{step_output}")

                # Store in context if specified
                if output_to_context:
                    state.set_context_variable(output_to_context, step_output)

                state.add_execution_record(
                    step_id=step_id,
                    agent_id=f"{provider}/{model}",
                    status="completed"
                )

                logger.info(f"Step {step_id} completed ({len(step_output)} chars)")

            except Exception as e:
                logger.error(f"Step {step_id} failed: {e}", exc_info=True)
                state.add_execution_record(
                    step_id=step_id,
                    agent_id=f"{provider}/{model}",
                    status="failed",
                    error=str(e)
                )
                raise Exception(f"Workflow step {step_id} failed: {e}")

        # Combine outputs
        if step_outputs:
            final_output = self._combine_outputs(step_outputs, workflow_name)
        else:
            final_output = "Workflow completed but no steps produced output."

        logger.info(f"Multi-provider workflow completed: {len(step_outputs)} steps")

        return final_output

    async def _get_tools_for_step(
        self,
        tools_config: List[str],
        org_id: str
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Get LiteLLM-formatted tools for a workflow step.

        Args:
            tools_config: List of tool names or MCP server names
            org_id: Organization ID

        Returns:
            List of tools in OpenAI format, or None if no tools
        """
        from app.mcp.client import mcp_manager
        from app.mcp.models import MCPServerConfig
        from app.agents.litellm_providers import mcp_tool_to_litellm_tool

        tools = []

        # Get MCP servers configured for the organization
        org = await self.db.organizations.find_one({"_id": ObjectId(org_id)})
        mcp_servers = org.get("mcp_servers", {}) if org else {}

        for tool_name in tools_config:
            # Check if it's an MCP server
            if tool_name in mcp_servers:
                server_config = mcp_servers[tool_name]
                try:
                    config = MCPServerConfig(name=tool_name, **server_config)
                    client = mcp_manager.get_client(tool_name, config)
                    mcp_tools = await client.discover_tools()

                    for mcp_tool in mcp_tools:
                        tools.append(mcp_tool_to_litellm_tool(mcp_tool))

                    logger.info(f"Loaded {len(mcp_tools)} tools from MCP server: {tool_name}")
                except Exception as e:
                    logger.warning(f"Failed to load MCP tools from {tool_name}: {e}")

        return tools if tools else None

    async def _execute_step_tools(
        self,
        tool_calls: List[Any],
        tools_config: List[str],
        org_id: str
    ) -> Dict[str, Any]:
        """
        Execute tool calls from a workflow step.

        Args:
            tool_calls: List of tool calls from LLM response
            tools_config: Tool configuration
            org_id: Organization ID

        Returns:
            Dictionary of tool results
        """
        from app.mcp.client import mcp_manager

        results = {}

        for tool_call in tool_calls:
            func_name = tool_call.function.name
            try:
                func_args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                func_args = {}

            # Find and execute tool
            result = None
            for client in mcp_manager.get_all_clients().values():
                try:
                    available_tools = await client.discover_tools()
                    tool_names = [t.name for t in available_tools]
                    if func_name in tool_names:
                        result = await client.call_tool(func_name, func_args)
                        break
                except Exception as e:
                    logger.warning(f"Error checking tool in client: {e}")

            if result is not None:
                results[func_name] = result
            else:
                results[func_name] = {"error": f"Tool '{func_name}' not found"}

        return results

    # =========================================================================
    # Predefined Workflow Patterns
    # =========================================================================

    async def execute_plan_and_execute_workflow(
        self,
        user_message: str,
        user_id: str,
        org_id: str,
        planning_model: str = "gpt-4-turbo",
        execution_model: str = "claude-3-haiku-20240307",
        planning_prompt: Optional[str] = None,
        execution_prompt: Optional[str] = None,
        tools: Optional[List[str]] = None
    ) -> str:
        """
        Execute a common plan-and-execute workflow pattern.

        Uses a powerful model (GPT-4) for planning and a faster/cheaper model
        (Claude Haiku) for execution.

        Args:
            user_message: User's request
            user_id: User ID
            org_id: Organization ID
            planning_model: Model for planning step
            execution_model: Model for execution step
            planning_prompt: Custom planning prompt
            execution_prompt: Custom execution prompt
            tools: List of tools available during execution

        Returns:
            Final workflow output
        """
        default_planning_prompt = """You are an expert planner. Analyze the user's request and create a detailed, step-by-step plan to accomplish it.

Your plan should:
1. Break down the task into clear, actionable steps
2. Identify any information that needs to be gathered
3. Specify the order of operations
4. Note any potential challenges or considerations

Provide your plan in a structured format."""

        default_execution_prompt = """You are an efficient executor. Follow this plan exactly:

{{context.plan}}

Execute each step of the plan and provide the results. Be thorough but concise."""

        workflow_config = {
            "name": "Plan and Execute",
            "steps": [
                {
                    "id": "plan",
                    "name": "Planning",
                    "provider": planning_model.split("/")[0] if "/" in planning_model else "openai",
                    "model": planning_model.split("/")[-1] if "/" in planning_model else planning_model,
                    "system_prompt": planning_prompt or default_planning_prompt,
                    "temperature": 0.7,
                    "output_to_context": "plan"
                },
                {
                    "id": "execute",
                    "name": "Execution",
                    "provider": execution_model.split("/")[0] if "/" in execution_model else "anthropic",
                    "model": execution_model.split("/")[-1] if "/" in execution_model else execution_model,
                    "system_prompt": execution_prompt or default_execution_prompt,
                    "temperature": 0.3,
                    "tools": tools or []
                }
            ]
        }

        return await self.execute_multi_provider_workflow(
            workflow_config=workflow_config,
            user_message=user_message,
            user_id=user_id,
            org_id=org_id
        )

    async def execute_research_workflow(
        self,
        user_message: str,
        user_id: str,
        org_id: str,
        tools: Optional[List[str]] = None
    ) -> str:
        """
        Execute a research workflow with gather, analyze, and summarize steps.

        Args:
            user_message: Research query
            user_id: User ID
            org_id: Organization ID
            tools: List of research tools (e.g., web_search, document_lookup)

        Returns:
            Research summary
        """
        workflow_config = {
            "name": "Research Workflow",
            "steps": [
                {
                    "id": "gather",
                    "name": "Information Gathering",
                    "provider": "openai",
                    "model": "gpt-4-turbo",
                    "system_prompt": """You are a research assistant. Gather relevant information about the user's query.
Use available tools to search for information. Be thorough and collect data from multiple sources.""",
                    "tools": tools or [],
                    "temperature": 0.5,
                    "output_to_context": "gathered_info"
                },
                {
                    "id": "analyze",
                    "name": "Analysis",
                    "provider": "anthropic",
                    "model": "claude-3-sonnet-20240229",
                    "system_prompt": """You are an analyst. Analyze the gathered information:

{{context.gathered_info}}

Identify key findings, patterns, and insights. Note any contradictions or gaps in the information.""",
                    "temperature": 0.3,
                    "output_to_context": "analysis"
                },
                {
                    "id": "summarize",
                    "name": "Summary",
                    "provider": "anthropic",
                    "model": "claude-3-haiku-20240307",
                    "system_prompt": """Create a clear, concise summary of this analysis:

{{context.analysis}}

Include key findings and actionable recommendations.""",
                    "temperature": 0.3
                }
            ]
        }

        return await self.execute_multi_provider_workflow(
            workflow_config=workflow_config,
            user_message=user_message,
            user_id=user_id,
            org_id=org_id
        )


# Global singleton
_workflow_engine: Optional[WorkflowEngine] = None


def get_workflow_engine(db: AsyncIOMotorDatabase) -> WorkflowEngine:
    """
    Get or create global WorkflowEngine instance.

    Args:
        db: MongoDB database

    Returns:
        WorkflowEngine instance
    """
    global _workflow_engine
    if _workflow_engine is None:
        _workflow_engine = WorkflowEngine(db)
    return _workflow_engine
