"""
Workflow Executor for multi-agent patterns.

Executes workflow agents using fast-agent patterns:
- Chain: Sequential agent execution (A → B → C)
- Parallel: Fan-out/fan-in pattern
- Router: LLM-based intelligent routing
- Orchestrator: Task decomposition and coordination
- Evaluator-Optimizer: Generate-evaluate-refine loop
- Agents-as-Tools: Hierarchical agent orchestration

This module translates MongoDB workflow configurations to fast-agent
decorators and manages the execution lifecycle.
"""
import asyncio
import logging
from typing import AsyncIterator, Dict, Any, List, Optional
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.agents.events import AgentEvent, AgentEventType
from app.agents.runtime import AgentRuntime
from app.models.agent import (
    WorkflowConfig,
    ChainConfig,
    ParallelConfig,
    RouterConfig,
    OrchestratorConfig,
    EvaluatorOptimizerConfig,
    AgentsAsToolsConfig,
)

logger = logging.getLogger(__name__)


class WorkflowExecutor:
    """
    Executes workflow agents using fast-agent patterns.

    Translates MongoDB workflow_config to fast-agent execution patterns
    and streams events back to the caller.
    """

    def __init__(self, db: AsyncIOMotorDatabase, agent_runtime: Optional[AgentRuntime] = None):
        """
        Initialize workflow executor.

        Args:
            db: MongoDB database instance
            agent_runtime: Optional AgentRuntime instance (created if not provided)
        """
        self.db = db
        self.agent_runtime = agent_runtime or AgentRuntime(db)
        self._agent_cache: Dict[str, Dict[str, Any]] = {}

    async def _get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """
        Get agent document from database with caching.

        Args:
            agent_id: Agent ID to fetch

        Returns:
            Agent document or None if not found
        """
        if agent_id in self._agent_cache:
            return self._agent_cache[agent_id]

        from bson import ObjectId
        agent = await self.db.agents.find_one({"_id": ObjectId(agent_id)})
        if agent:
            self._agent_cache[agent_id] = agent
        return agent

    async def _clear_cache(self):
        """Clear the agent cache."""
        self._agent_cache.clear()

    async def _execute_child_agent(
        self,
        agent: Dict[str, Any],
        message: str,
        user_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute a single child agent and stream its response.

        Directly uses AgentRuntime to avoid workflow recursion.

        Args:
            agent: Agent document from MongoDB
            message: Message to send to agent
            user_id: User ID executing the agent
            context: Optional variable context

        Yields:
            AgentEvent objects
        """
        agent_id = str(agent.get("_id"))

        # Call execute_agent which returns an async iterator
        result = await self.agent_runtime.execute_agent(
            agent_id=agent_id,
            user_id=user_id,
            user_message=message,
            conversation_id=None,  # Child agents don't use conversation
            conversation_history=[],
            runtime_context=context,
            streaming=True
        )

        # If result is an async iterator, yield from it
        if hasattr(result, '__aiter__'):
            async for event in result:
                yield event
        else:
            # If it's a string, wrap in a chunk event
            yield AgentEvent.chunk(str(result))

    async def execute(
        self,
        workflow_agent: Dict[str, Any],
        input_message: str,
        user_id: str,
        conversation_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute a workflow agent.

        Args:
            workflow_agent: Workflow agent document from MongoDB
            input_message: User input message
            user_id: User ID executing the workflow
            conversation_id: Optional conversation ID for context
            context: Optional variable context

        Yields:
            AgentEvent objects for streaming
        """
        workflow_config = workflow_agent.get("workflow_config")
        if not workflow_config:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "No workflow_config found in agent"}
            )
            return

        pattern = workflow_config.get("pattern")
        if not pattern:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "No pattern specified in workflow_config"}
            )
            return

        # Emit workflow start event
        yield AgentEvent(
            type=AgentEventType.WORKFLOW_START,
            data={
                "pattern": pattern,
                "workflow_agent_id": str(workflow_agent.get("_id")),
                "workflow_name": workflow_agent.get("name"),
            }
        )

        try:
            # Route to appropriate pattern executor
            if pattern == "chain":
                async for event in self._execute_chain(
                    workflow_agent, workflow_config, input_message, user_id, context
                ):
                    yield event

            elif pattern == "parallel":
                async for event in self._execute_parallel(
                    workflow_agent, workflow_config, input_message, user_id, context
                ):
                    yield event

            elif pattern == "router":
                async for event in self._execute_router(
                    workflow_agent, workflow_config, input_message, user_id, context
                ):
                    yield event

            elif pattern == "orchestrator":
                async for event in self._execute_orchestrator(
                    workflow_agent, workflow_config, input_message, user_id, context
                ):
                    yield event

            elif pattern == "evaluator_optimizer":
                async for event in self._execute_evaluator_optimizer(
                    workflow_agent, workflow_config, input_message, user_id, context
                ):
                    yield event

            elif pattern == "agents_as_tools":
                async for event in self._execute_agents_as_tools(
                    workflow_agent, workflow_config, input_message, user_id, context
                ):
                    yield event

            else:
                yield AgentEvent(
                    type=AgentEventType.ERROR,
                    data={"message": f"Unknown workflow pattern: {pattern}"}
                )
                return

            # Emit workflow complete event
            yield AgentEvent(
                type=AgentEventType.WORKFLOW_COMPLETE,
                data={"pattern": pattern}
            )

        except asyncio.TimeoutError:
            timeout = workflow_config.get("timeout_seconds", 300)
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": f"Workflow timed out after {timeout} seconds"}
            )

        except Exception as e:
            logger.exception(f"Workflow execution error: {e}")
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": f"Workflow execution failed: {str(e)}"}
            )

        finally:
            await self._clear_cache()

    # =========================================================================
    # Pattern Executors
    # =========================================================================

    async def _execute_chain(
        self,
        workflow_agent: Dict[str, Any],
        workflow_config: Dict[str, Any],
        input_message: str,
        user_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute Chain workflow pattern.

        Executes agents sequentially, passing output to next agent.

        Args:
            workflow_agent: Workflow agent document
            workflow_config: Workflow configuration
            input_message: Initial input message
            user_id: User ID
            context: Variable context

        Yields:
            AgentEvent objects
        """
        chain_config = workflow_config.get("chain", {})
        sequence = chain_config.get("sequence", [])
        cumulative = chain_config.get("cumulative", False)

        if len(sequence) < 2:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "Chain requires at least 2 agents"}
            )
            return

        current_input = input_message
        all_outputs: List[str] = []

        for i, agent_id in enumerate(sequence):
            # Get agent
            agent = await self._get_agent(agent_id)
            if not agent:
                yield AgentEvent(
                    type=AgentEventType.ERROR,
                    data={"message": f"Agent not found: {agent_id}"}
                )
                return

            # Emit step start
            yield AgentEvent(
                type=AgentEventType.WORKFLOW_STEP_START,
                data={
                    "step": i + 1,
                    "total_steps": len(sequence),
                    "agent_id": agent_id,
                    "agent_name": agent.get("name"),
                    "pattern": "chain",
                }
            )

            # Build input for this step
            if cumulative and all_outputs:
                # Include all previous outputs
                step_input = f"Previous outputs:\n\n"
                for j, output in enumerate(all_outputs):
                    step_input += f"Step {j + 1} output:\n{output}\n\n"
                step_input += f"Current task:\n{current_input}"
            else:
                step_input = current_input

            # Execute agent
            step_output = ""
            async for event in self._execute_child_agent(
                agent=agent,
                message=step_input,
                user_id=user_id,
                context=context,
            ):
                # Forward streaming events
                if event.type == AgentEventType.CHUNK:
                    step_output += event.content or ""
                    yield event
                elif event.type == AgentEventType.ERROR:
                    yield event
                    return

            all_outputs.append(step_output)
            current_input = step_output

            # Emit step complete
            yield AgentEvent(
                type=AgentEventType.WORKFLOW_STEP_COMPLETE,
                data={
                    "step": i + 1,
                    "agent_id": agent_id,
                    "agent_name": agent.get("name"),
                    "output_preview": step_output[:200] + "..." if len(step_output) > 200 else step_output,
                }
            )

    async def _execute_parallel(
        self,
        workflow_agent: Dict[str, Any],
        workflow_config: Dict[str, Any],
        input_message: str,
        user_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute Parallel workflow pattern.

        Sends same input to multiple agents simultaneously, then optionally
        combines results with a fan-in agent.

        Args:
            workflow_agent: Workflow agent document
            workflow_config: Workflow configuration
            input_message: Input message
            user_id: User ID
            context: Variable context

        Yields:
            AgentEvent objects
        """
        parallel_config = workflow_config.get("parallel", {})
        fan_out = parallel_config.get("fan_out", [])
        fan_in_id = parallel_config.get("fan_in")
        include_request = parallel_config.get("include_request", True)

        if len(fan_out) < 2:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "Parallel requires at least 2 fan-out agents"}
            )
            return

        # Emit parallel start
        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_START,
            data={
                "step": 1,
                "total_steps": 2 if fan_in_id else 1,
                "pattern": "parallel",
                "phase": "fan_out",
                "agent_count": len(fan_out),
            }
        )

        # Execute all fan-out agents in parallel
        async def execute_agent(agent_id: str) -> tuple[str, str, str]:
            """Execute single agent and return (agent_id, agent_name, output)."""
            agent = await self._get_agent(agent_id)
            if not agent:
                return agent_id, "Unknown", f"Error: Agent {agent_id} not found"

            output = ""
            async for event in self._execute_child_agent(
                agent=agent,
                message=input_message,
                user_id=user_id,
                context=context,
            ):
                if event.type == AgentEventType.CHUNK:
                    output += event.content or ""

            return agent_id, agent.get("name", "Unknown"), output

        # Run all agents in parallel
        tasks = [execute_agent(agent_id) for agent_id in fan_out]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect results
        agent_outputs: List[Dict[str, str]] = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Parallel agent error: {result}")
                continue
            agent_id, agent_name, output = result
            agent_outputs.append({
                "agent_id": agent_id,
                "agent_name": agent_name,
                "output": output,
            })

        # Emit parallel results
        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_COMPLETE,
            data={
                "step": 1,
                "phase": "fan_out",
                "results_count": len(agent_outputs),
            }
        )

        # If no fan-in, combine and return results
        if not fan_in_id:
            combined_output = "\n\n---\n\n".join([
                f"**{r['agent_name']}:**\n{r['output']}"
                for r in agent_outputs
            ])
            # Stream combined output
            for chunk in [combined_output[i:i+50] for i in range(0, len(combined_output), 50)]:
                yield AgentEvent(
                    type=AgentEventType.TOKEN,
                    data={"token": chunk}
                )
            return

        # Fan-in: aggregate results
        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_START,
            data={
                "step": 2,
                "total_steps": 2,
                "pattern": "parallel",
                "phase": "fan_in",
                "agent_id": fan_in_id,
            }
        )

        fan_in_agent = await self._get_agent(fan_in_id)
        if not fan_in_agent:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": f"Fan-in agent not found: {fan_in_id}"}
            )
            return

        # Build fan-in input
        fan_in_input = ""
        if include_request:
            fan_in_input = f"Original request:\n{input_message}\n\n"
        fan_in_input += "Results from parallel agents:\n\n"
        for r in agent_outputs:
            fan_in_input += f"**{r['agent_name']}:**\n{r['output']}\n\n---\n\n"
        fan_in_input += "\nPlease synthesize these results."

        # Execute fan-in agent
        async for event in self._execute_child_agent(
            agent=fan_in_agent,
            message=fan_in_input,
            user_id=user_id,
            context=context,
        ):
            yield event

        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_COMPLETE,
            data={
                "step": 2,
                "phase": "fan_in",
                "agent_id": fan_in_id,
            }
        )

    async def _execute_router(
        self,
        workflow_agent: Dict[str, Any],
        workflow_config: Dict[str, Any],
        input_message: str,
        user_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute Router workflow pattern.

        Uses LLM to decide which agent should handle the request.

        Args:
            workflow_agent: Workflow agent document
            workflow_config: Workflow configuration
            input_message: Input message
            user_id: User ID
            context: Variable context

        Yields:
            AgentEvent objects
        """
        router_config = workflow_config.get("router", {})
        agent_ids = router_config.get("agents", [])
        routing_instruction = router_config.get("routing_instruction", "")

        if len(agent_ids) < 2:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "Router requires at least 2 agents"}
            )
            return

        # Get all agents to build routing prompt
        agents_info = []
        for agent_id in agent_ids:
            agent = await self._get_agent(agent_id)
            if agent:
                agents_info.append({
                    "id": agent_id,
                    "name": agent.get("name"),
                    "description": agent.get("system_prompt_template", "")[:200],
                })

        # Emit routing start
        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_START,
            data={
                "step": 1,
                "total_steps": 2,
                "pattern": "router",
                "phase": "routing",
            }
        )

        # Build routing prompt
        routing_prompt = f"""You are a routing agent. Based on the user's message, decide which agent should handle the request.

Available agents:
{chr(10).join([f"- {a['name']} (ID: {a['id']}): {a['description']}" for a in agents_info])}

{routing_instruction}

User message: {input_message}

Respond with ONLY the agent ID that should handle this request. No explanation."""

        # Use workflow model for routing decision
        from app.agents.litellm_providers import chat_completion

        model_config = workflow_agent.get("model_config", {})
        provider = model_config.get("provider", "openai")
        model = model_config.get("model", "gpt-4-turbo")

        try:
            routing_response = await chat_completion(
                provider=provider,
                model=model,
                messages=[{"role": "user", "content": routing_prompt}],
                temperature=0.1,  # Low temperature for deterministic routing
            )

            selected_agent_id = routing_response.strip()

            # Validate selection
            if selected_agent_id not in agent_ids:
                # Try to find partial match
                for aid in agent_ids:
                    if aid in selected_agent_id or selected_agent_id in aid:
                        selected_agent_id = aid
                        break
                else:
                    # Default to first agent
                    selected_agent_id = agent_ids[0]

        except Exception as e:
            logger.error(f"Routing decision failed: {e}")
            selected_agent_id = agent_ids[0]

        selected_agent = await self._get_agent(selected_agent_id)

        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_COMPLETE,
            data={
                "step": 1,
                "phase": "routing",
                "selected_agent_id": selected_agent_id,
                "selected_agent_name": selected_agent.get("name") if selected_agent else "Unknown",
            }
        )

        # Execute selected agent
        if not selected_agent:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": f"Selected agent not found: {selected_agent_id}"}
            )
            return

        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_START,
            data={
                "step": 2,
                "total_steps": 2,
                "pattern": "router",
                "phase": "execution",
                "agent_id": selected_agent_id,
                "agent_name": selected_agent.get("name"),
            }
        )

        async for event in self._execute_child_agent(
            agent=selected_agent,
            message=input_message,
            user_id=user_id,
            context=context,
        ):
            yield event

        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_COMPLETE,
            data={
                "step": 2,
                "phase": "execution",
                "agent_id": selected_agent_id,
            }
        )

    async def _execute_orchestrator(
        self,
        workflow_agent: Dict[str, Any],
        workflow_config: Dict[str, Any],
        input_message: str,
        user_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute Orchestrator workflow pattern.

        LLM breaks down complex tasks into subtasks and coordinates agents.

        Args:
            workflow_agent: Workflow agent document
            workflow_config: Workflow configuration
            input_message: Input message
            user_id: User ID
            context: Variable context

        Yields:
            AgentEvent objects
        """
        orchestrator_config = workflow_config.get("orchestrator", {})
        agent_ids = orchestrator_config.get("agents", [])
        plan_type = orchestrator_config.get("plan_type", "full")
        instruction = orchestrator_config.get("instruction", "")

        if len(agent_ids) < 2:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "Orchestrator requires at least 2 agents"}
            )
            return

        # Get all agents info
        agents_info = []
        for agent_id in agent_ids:
            agent = await self._get_agent(agent_id)
            if agent:
                agents_info.append({
                    "id": agent_id,
                    "name": agent.get("name"),
                    "capabilities": agent.get("system_prompt_template", "")[:300],
                })

        # Emit planning start
        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_START,
            data={
                "step": 1,
                "pattern": "orchestrator",
                "phase": "planning",
                "plan_type": plan_type,
            }
        )

        # Build planning prompt
        planning_prompt = f"""You are an orchestrator agent. Break down the user's request into subtasks and assign each to the most appropriate agent.

Available agents:
{chr(10).join([f"- {a['name']} (ID: {a['id']}): {a['capabilities']}" for a in agents_info])}

{instruction}

User request: {input_message}

Create a plan as a JSON array of steps:
[
  {{"agent_id": "...", "agent_name": "...", "task": "specific task description"}},
  ...
]

Respond with ONLY the JSON array, no other text."""

        # Get plan from LLM
        from app.agents.litellm_providers import chat_completion
        import json

        model_config = workflow_agent.get("model_config", {})
        provider = model_config.get("provider", "openai")
        model = model_config.get("model", "gpt-4-turbo")

        try:
            plan_response = await chat_completion(
                provider=provider,
                model=model,
                messages=[{"role": "user", "content": planning_prompt}],
                temperature=0.3,
            )

            # Parse plan
            plan_text = plan_response.strip()
            # Extract JSON from response
            if "```json" in plan_text:
                plan_text = plan_text.split("```json")[1].split("```")[0]
            elif "```" in plan_text:
                plan_text = plan_text.split("```")[1].split("```")[0]

            plan = json.loads(plan_text)

        except Exception as e:
            logger.error(f"Planning failed: {e}")
            # Fallback: simple sequential plan
            plan = [
                {"agent_id": aid, "agent_name": agents_info[i]["name"], "task": input_message}
                for i, aid in enumerate(agent_ids[:3])
            ]

        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_COMPLETE,
            data={
                "step": 1,
                "phase": "planning",
                "plan_steps": len(plan),
            }
        )

        # Execute plan
        results = []
        for i, step in enumerate(plan):
            agent_id = step.get("agent_id")
            task = step.get("task", input_message)

            agent = await self._get_agent(agent_id)
            if not agent:
                continue

            yield AgentEvent(
                type=AgentEventType.WORKFLOW_STEP_START,
                data={
                    "step": i + 2,
                    "total_steps": len(plan) + 1,
                    "pattern": "orchestrator",
                    "phase": "execution",
                    "agent_id": agent_id,
                    "agent_name": agent.get("name"),
                    "task": task[:100],
                }
            )

            # Build task input with context from previous steps
            task_input = task
            if results:
                task_input = f"Previous results:\n"
                for r in results:
                    task_input += f"- {r['agent_name']}: {r['output'][:200]}...\n"
                task_input += f"\nYour task: {task}"

            step_output = ""
            async for event in self._execute_child_agent(
                agent=agent,
                message=task_input,
                user_id=user_id,
                context=context,
            ):
                if event.type == AgentEventType.CHUNK:
                    step_output += event.content or ""
                    yield event
                elif event.type == AgentEventType.ERROR:
                    yield event

            results.append({
                "agent_id": agent_id,
                "agent_name": agent.get("name"),
                "task": task,
                "output": step_output,
            })

            yield AgentEvent(
                type=AgentEventType.WORKFLOW_STEP_COMPLETE,
                data={
                    "step": i + 2,
                    "agent_id": agent_id,
                }
            )

    async def _execute_evaluator_optimizer(
        self,
        workflow_agent: Dict[str, Any],
        workflow_config: Dict[str, Any],
        input_message: str,
        user_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute Evaluator-Optimizer workflow pattern.

        Generate-evaluate-refine loop until quality threshold is met.

        Args:
            workflow_agent: Workflow agent document
            workflow_config: Workflow configuration
            input_message: Input message
            user_id: User ID
            context: Variable context

        Yields:
            AgentEvent objects
        """
        eval_config = workflow_config.get("evaluator_optimizer", {})
        generator_id = eval_config.get("generator")
        evaluator_id = eval_config.get("evaluator")
        min_rating = eval_config.get("min_rating", "GOOD")
        max_refinements = eval_config.get("max_refinements", 3)
        refinement_instruction = eval_config.get("refinement_instruction", "")

        if not generator_id or not evaluator_id:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "Evaluator-Optimizer requires generator and evaluator agents"}
            )
            return

        generator = await self._get_agent(generator_id)
        evaluator = await self._get_agent(evaluator_id)

        if not generator or not evaluator:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "Generator or evaluator agent not found"}
            )
            return

        rating_levels = ["POOR", "ACCEPTABLE", "GOOD", "EXCELLENT"]
        min_rating_index = rating_levels.index(min_rating) if min_rating in rating_levels else 2

        current_input = input_message
        current_output = ""
        iteration = 0

        while iteration < max_refinements:
            iteration += 1

            # Generate
            yield AgentEvent(
                type=AgentEventType.WORKFLOW_STEP_START,
                data={
                    "step": iteration * 2 - 1,
                    "pattern": "evaluator_optimizer",
                    "phase": "generate",
                    "iteration": iteration,
                    "agent_id": generator_id,
                    "agent_name": generator.get("name"),
                }
            )

            current_output = ""
            async for event in self._execute_child_agent(
                agent=generator,
                message=current_input,
                user_id=user_id,
                context=context,
            ):
                if event.type == AgentEventType.CHUNK:
                    current_output += event.content or ""
                    yield event

            yield AgentEvent(
                type=AgentEventType.WORKFLOW_STEP_COMPLETE,
                data={
                    "step": iteration * 2 - 1,
                    "phase": "generate",
                    "iteration": iteration,
                }
            )

            # Evaluate
            yield AgentEvent(
                type=AgentEventType.WORKFLOW_STEP_START,
                data={
                    "step": iteration * 2,
                    "pattern": "evaluator_optimizer",
                    "phase": "evaluate",
                    "iteration": iteration,
                    "agent_id": evaluator_id,
                    "agent_name": evaluator.get("name"),
                }
            )

            eval_prompt = f"""Evaluate the following content and provide:
1. A rating: POOR, ACCEPTABLE, GOOD, or EXCELLENT
2. Specific feedback for improvement

Original request: {input_message}

Content to evaluate:
{current_output}

Respond in this exact format:
RATING: [rating]
FEEDBACK: [feedback]"""

            eval_output = ""
            async for event in self._execute_child_agent(
                agent=evaluator,
                message=eval_prompt,
                user_id=user_id,
                context=context,
            ):
                if event.type == AgentEventType.CHUNK:
                    eval_output += event.content or ""

            # Parse rating
            rating = "ACCEPTABLE"
            feedback = eval_output
            for line in eval_output.split("\n"):
                if line.startswith("RATING:"):
                    rating = line.replace("RATING:", "").strip().upper()
                elif line.startswith("FEEDBACK:"):
                    feedback = line.replace("FEEDBACK:", "").strip()

            rating_index = rating_levels.index(rating) if rating in rating_levels else 1

            yield AgentEvent(
                type=AgentEventType.WORKFLOW_STEP_COMPLETE,
                data={
                    "step": iteration * 2,
                    "phase": "evaluate",
                    "iteration": iteration,
                    "rating": rating,
                    "meets_threshold": rating_index >= min_rating_index,
                }
            )

            # Check if quality threshold met
            if rating_index >= min_rating_index:
                break

            # Prepare refinement input
            current_input = f"""Please improve the following content based on the feedback.

Original request: {input_message}

Current content:
{current_output}

Feedback: {feedback}

{refinement_instruction}

Please provide an improved version."""

        # Final output already streamed during last generation

    async def _execute_agents_as_tools(
        self,
        workflow_agent: Dict[str, Any],
        workflow_config: Dict[str, Any],
        input_message: str,
        user_id: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute Agents-as-Tools workflow pattern.

        One coordinator agent orchestrates child agents as callable tools.

        Args:
            workflow_agent: Workflow agent document
            workflow_config: Workflow configuration
            input_message: Input message
            user_id: User ID
            context: Variable context

        Yields:
            AgentEvent objects
        """
        tools_config = workflow_config.get("agents_as_tools", {})
        coordinator_instruction = tools_config.get("coordinator_instruction", "")
        child_agent_ids = tools_config.get("child_agents", [])

        if not child_agent_ids:
            yield AgentEvent(
                type=AgentEventType.ERROR,
                data={"message": "Agents-as-Tools requires at least one child agent"}
            )
            return

        # Get child agents
        child_agents = []
        for agent_id in child_agent_ids:
            agent = await self._get_agent(agent_id)
            if agent:
                child_agents.append({
                    "id": agent_id,
                    "name": agent.get("name"),
                    "description": agent.get("system_prompt_template", "")[:200],
                })

        # Build coordinator prompt with tool descriptions
        coordinator_prompt = f"""{coordinator_instruction}

You have access to the following specialist agents as tools:

{chr(10).join([f"- call_{a['name'].lower().replace(' ', '_')}(task): {a['description']}" for a in child_agents])}

To use a tool, respond with:
CALL: agent_name
TASK: specific task for that agent

After receiving the result, you can call another tool or provide your final response.

User request: {input_message}"""

        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_START,
            data={
                "step": 1,
                "pattern": "agents_as_tools",
                "phase": "coordination",
                "child_agents": [a["name"] for a in child_agents],
            }
        )

        # Simple implementation: use LLM to decide which agent to call
        from app.agents.litellm_providers import chat_completion

        model_config = workflow_agent.get("model_config", {})
        provider = model_config.get("provider", "openai")
        model = model_config.get("model", "gpt-4-turbo")

        max_iterations = 5
        iteration = 0
        conversation_history = [{"role": "user", "content": coordinator_prompt}]

        while iteration < max_iterations:
            iteration += 1

            # Get coordinator response
            response = await chat_completion(
                provider=provider,
                model=model,
                messages=conversation_history,
                temperature=0.7,
            )

            conversation_history.append({"role": "assistant", "content": response})

            # Check if calling a tool
            if "CALL:" in response and "TASK:" in response:
                # Parse tool call
                lines = response.split("\n")
                agent_name = None
                task = None
                for line in lines:
                    if line.startswith("CALL:"):
                        agent_name = line.replace("CALL:", "").strip()
                    elif line.startswith("TASK:"):
                        task = line.replace("TASK:", "").strip()

                if agent_name and task:
                    # Find matching agent
                    target_agent = None
                    for ca in child_agents:
                        if agent_name.lower() in ca["name"].lower() or ca["name"].lower() in agent_name.lower():
                            target_agent = await self._get_agent(ca["id"])
                            break

                    if target_agent:
                        yield AgentEvent(
                            type=AgentEventType.WORKFLOW_STEP_START,
                            data={
                                "step": iteration + 1,
                                "pattern": "agents_as_tools",
                                "phase": "tool_call",
                                "agent_name": target_agent.get("name"),
                                "task": task[:100],
                            }
                        )

                        # Execute child agent
                        tool_output = ""
                        async for event in self._execute_child_agent(
                            agent=target_agent,
                            message=task,
                            user_id=user_id,
                            context=context,
                        ):
                            if event.type == AgentEventType.CHUNK:
                                tool_output += event.content or ""

                        # Add result to conversation
                        conversation_history.append({
                            "role": "user",
                            "content": f"Result from {target_agent.get('name')}:\n{tool_output}"
                        })

                        yield AgentEvent(
                            type=AgentEventType.WORKFLOW_STEP_COMPLETE,
                            data={
                                "step": iteration + 1,
                                "phase": "tool_call",
                                "agent_name": target_agent.get("name"),
                            }
                        )
                    else:
                        # Agent not found, tell coordinator
                        conversation_history.append({
                            "role": "user",
                            "content": f"Error: Agent '{agent_name}' not found. Available agents: {[a['name'] for a in child_agents]}"
                        })
            else:
                # No tool call, this is the final response
                # Stream it
                for chunk in [response[i:i+50] for i in range(0, len(response), 50)]:
                    yield AgentEvent(
                        type=AgentEventType.TOKEN,
                        data={"token": chunk}
                    )
                break

        yield AgentEvent(
            type=AgentEventType.WORKFLOW_STEP_COMPLETE,
            data={
                "step": 1,
                "pattern": "agents_as_tools",
                "phase": "coordination",
                "iterations": iteration,
            }
        )
