"""
Workflow execution engine.

Orchestrates multi-agent workflows with conditional branching and state management.
"""
import logging
import re
from typing import Dict, Any, Optional, List
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.agents.runtime import AgentRuntime
from app.variables.service import VariableService
from app.variables.types import VariableScope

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
    - Sequential step execution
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
