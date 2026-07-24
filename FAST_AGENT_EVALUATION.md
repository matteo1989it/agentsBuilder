# Fast-Agent Integration Evaluation

## Overview

This document evaluates **fast-agent** as a solution for **agent-oriented workflows** (multi-agent orchestration), which is distinct from the **n8n-style process automation** in the Workflow Builder.

---

## Architectural Distinction

### Two Types of "Workflows" in the Platform

| Aspect | Agent Workflows (Fast-Agent) | Process Workflows (n8n-style) |
|--------|------------------------------|-------------------------------|
| **Location** | `/dashboard/agents` (new wizard) | `/dashboard/workflows` |
| **Purpose** | Multi-agent orchestration | Process automation |
| **Nodes** | Agents only | Triggers, data, logic, agents, etc. |
| **Focus** | Agent collaboration patterns | Data flow and integrations |
| **Example** | Research → Write → Review chain | Webhook → Transform → API → Notify |

### Visual Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        /dashboard/agents                             │
│                                                                      │
│  ┌──────────────────────┐    ┌────────────────────────────────────┐ │
│  │   Simple Agents      │    │   Workflow Agents (Fast-Agent)     │ │
│  │   (Current Wizard)   │    │   (NEW Wizard)                     │ │
│  │                      │    │                                    │ │
│  │  • Single agent      │    │  • Chain: A → B → C                │ │
│  │  • System prompt     │    │  • Parallel: fan-out/fan-in        │ │
│  │  • Model config      │    │  • Router: intelligent routing     │ │
│  │  • MCP tools         │    │  • Orchestrator: task decomposition│ │
│  │  • Variables         │    │  • Evaluator-Optimizer: refine     │ │
│  └──────────────────────┘    └────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                      /dashboard/workflows                            │
│                      (n8n-style Process Automation)                  │
│                                                                      │
│  ┌─────────┐    ┌─────────┐    ┌─────────────┐    ┌─────────┐      │
│  │ Trigger │───▶│ HTTP    │───▶│ Agent Node  │───▶│ Slack   │      │
│  │ (Cron)  │    │ Request │    │ (Simple OR  │    │ Notify  │      │
│  └─────────┘    └─────────┘    │  Workflow)  │    └─────────┘      │
│                                └─────────────┘                       │
│                                                                      │
│  Available Node Types:                                               │
│  • Triggers: Webhook, Schedule, Manual, Event                        │
│  • Data: HTTP, Database, File, API                                   │
│  • Logic: If/Else, Switch, Loop, Filter                              │
│  • Transform: Code, Map, Merge, Split                                │
│  • Agents: Simple Agent, Workflow Agent  ◄── Uses agents from above │
│  • Integrations: Slack, Email, Discord, etc.                         │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Fast-Agent: Agent Workflow Patterns

Fast-agent is specifically designed for **agent-to-agent collaboration**, not general process automation.

### Supported Patterns

#### 1. Chain (Sequential Execution)
```
Research Agent → Analysis Agent → Writer Agent → Editor Agent
```
Each agent's output becomes the next agent's input.

```python
@fast.chain(
    name="content_pipeline",
    sequence=["researcher", "analyst", "writer", "editor"]
)
```

#### 2. Parallel (Fan-Out/Fan-In)
```
                    ┌─► French Translator ─┐
User Input ────────►├─► German Translator ─┼─► Aggregator
                    └─► Spanish Translator─┘
```
Same input to multiple agents, results combined.

```python
@fast.parallel(
    name="translate_all",
    fan_out=["french", "german", "spanish"],
    fan_in="aggregator"
)
```

#### 3. Router (Intelligent Routing)
```
                    ┌─► Technical Support
User Query ─► LLM ──├─► Sales Agent
                    └─► General Support
```
LLM decides which agent handles the request.

```python
@fast.router(
    name="support_router",
    agents=["technical", "sales", "general"]
)
```

#### 4. Orchestrator (Task Decomposition)
```
Complex Task ─► Planner LLM ─┬─► Subtask 1 ─► Agent A
                             ├─► Subtask 2 ─► Agent B
                             └─► Subtask 3 ─► Agent C
                                              │
                             ◄── Results ─────┘
```
LLM breaks down complex tasks and coordinates agents.

```python
@fast.orchestrator(
    name="project_manager",
    agents=["researcher", "coder", "tester", "documenter"]
)
```

#### 5. Evaluator-Optimizer (Iterative Refinement)
```
Generator ──► Output ──► Evaluator ──► Feedback
    ▲                                     │
    └─────────── Refine ◄─────────────────┘
```
Generate-evaluate-refine loop until quality threshold.

```python
@fast.evaluator_optimizer(
    name="quality_content",
    generator="writer",
    evaluator="critic",
    min_rating="EXCELLENT",
    max_refinements=3
)
```

#### 6. Agents As Tools (Hierarchical)
```
Coordinator Agent
    │
    ├── calls ──► Specialist A (as tool)
    ├── calls ──► Specialist B (as tool)
    └── calls ──► Specialist C (as tool)
```
One agent orchestrates others as callable tools.

```python
@fast.agent(
    name="coordinator",
    instruction="Coordinate specialists to complete tasks",
    agents=["specialist_a", "specialist_b", "specialist_c"]
)
```

---

## Integration Plan

### Phase 1: Agent Workflow Wizard (in `/dashboard/agents`)

Create a new wizard for "Workflow Agent" type, separate from the simple agent wizard.

#### Step 1: Choose Pattern
```
┌─────────────────────────────────────────────────────────┐
│  Create Workflow Agent                                   │
│                                                          │
│  Select a workflow pattern:                              │
│                                                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│  │   Chain     │  │  Parallel   │  │   Router    │     │
│  │   A → B → C │  │  Fan-out    │  │  Intelligent│     │
│  │             │  │  /Fan-in    │  │  Routing    │     │
│  └─────────────┘  └─────────────┘  └─────────────┘     │
│                                                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐     │
│  │Orchestrator │  │ Evaluator-  │  │  Agents as  │     │
│  │   Task      │  │ Optimizer   │  │    Tools    │     │
│  │Decomposition│  │   Refine    │  │ Hierarchical│     │
│  └─────────────┘  └─────────────┘  └─────────────┘     │
└─────────────────────────────────────────────────────────┘
```

#### Step 2: Configure Pattern (example: Chain)
```
┌─────────────────────────────────────────────────────────┐
│  Configure Chain Workflow                                │
│                                                          │
│  Workflow Name: [Content Pipeline                    ]   │
│                                                          │
│  Agent Sequence:                                         │
│  ┌────────────────────────────────────────────────────┐ │
│  │ 1. [Select Agent ▼] Research Agent      [↑] [↓] [×]│ │
│  │ 2. [Select Agent ▼] Analysis Agent      [↑] [↓] [×]│ │
│  │ 3. [Select Agent ▼] Writer Agent        [↑] [↓] [×]│ │
│  │ 4. [Select Agent ▼] Editor Agent        [↑] [↓] [×]│ │
│  │                                                     │ │
│  │ [+ Add Agent to Chain]                              │ │
│  └────────────────────────────────────────────────────┘ │
│                                                          │
│  Options:                                                │
│  [x] Cumulative context (each agent sees all previous)   │
│  [ ] Pass only final output to next agent                │
└─────────────────────────────────────────────────────────┘
```

#### Step 3: Test & Review
```
┌─────────────────────────────────────────────────────────┐
│  Test Workflow                                           │
│                                                          │
│  Test Input: [Write an article about AI agents      ]    │
│                                                          │
│  [▶ Run Test]                                            │
│                                                          │
│  Execution Flow:                                         │
│  ┌────────────────────────────────────────────────────┐ │
│  │ ✓ Research Agent    (2.3s)  "Found 5 sources..."   │ │
│  │ ✓ Analysis Agent    (1.8s)  "Key themes: ..."      │ │
│  │ ⏳ Writer Agent      (running...)                   │ │
│  │ ○ Editor Agent      (pending)                       │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

### Phase 2: Agent Nodes in Process Workflows

In `/dashboard/workflows` (n8n-style builder), add "Agent" node type that can reference:
- Simple Agents
- Workflow Agents (created via fast-agent patterns)

#### Agent Node Configuration
```
┌─────────────────────────────────────────────────────────┐
│  Agent Node Configuration                                │
│                                                          │
│  Agent Type:  ○ Simple Agent  ● Workflow Agent          │
│                                                          │
│  Select Agent: [Content Pipeline (Chain)           ▼]   │
│                                                          │
│  Input Mapping:                                          │
│  ┌────────────────────────────────────────────────────┐ │
│  │ Agent Input    ◄──── {{$node.previous.output}}     │ │
│  └────────────────────────────────────────────────────┘ │
│                                                          │
│  Output: {{$node.agent.response}}                        │
│                                                          │
│  Options:                                                │
│  [ ] Wait for completion (sync)                          │
│  [x] Stream response to next node                        │
│  [ ] Include intermediate agent outputs                  │
└─────────────────────────────────────────────────────────┘
```

---

## Backend Architecture

### MongoDB Schema Updates

#### Agent Document (Updated)
```javascript
{
  _id: ObjectId,
  org_id: ObjectId,
  name: String,
  type: String,  // "simple" | "workflow"

  // For simple agents (existing)
  system_prompt_template: String,
  model_config: { provider, model, temperature, max_tokens },
  tools: [...],

  // For workflow agents (NEW)
  workflow_config: {
    pattern: String,  // "chain" | "parallel" | "router" | "orchestrator" | "evaluator_optimizer" | "agents_as_tools"

    // Chain-specific
    sequence: [ObjectId],  // Agent IDs in order
    cumulative: Boolean,

    // Parallel-specific
    fan_out: [ObjectId],   // Agent IDs for parallel execution
    fan_in: ObjectId,      // Aggregator agent ID (optional)
    include_request: Boolean,

    // Router-specific
    agents: [ObjectId],    // Agent IDs to route between
    routing_instruction: String,

    // Orchestrator-specific
    agents: [ObjectId],
    plan_type: String,     // "full" | "iterative"
    plan_iterations: Number,

    // Evaluator-Optimizer-specific
    generator: ObjectId,
    evaluator: ObjectId,
    min_rating: String,    // "GOOD" | "EXCELLENT"
    max_refinements: Number,

    // Agents-as-Tools-specific
    coordinator_instruction: String,
    child_agents: [ObjectId],
    history_mode: String,  // "scratch" | "fork" | "fork_and_merge"
  }
}
```

### New Backend Components

```
backend/app/agents/
├── runtime.py              # Existing - for simple agents
├── workflow_executor.py    # NEW - fast-agent wrapper
├── workflow_patterns/      # NEW
│   ├── __init__.py
│   ├── chain.py
│   ├── parallel.py
│   ├── router.py
│   ├── orchestrator.py
│   └── evaluator_optimizer.py
└── workflow_adapter.py     # NEW - MongoDB to fast-agent translation
```

### WorkflowExecutor Class

```python
class WorkflowExecutor:
    """
    Executes workflow agents using fast-agent patterns.
    Translates MongoDB workflow_config to fast-agent decorators.
    """

    async def execute(
        self,
        workflow_agent: Dict[str, Any],
        input_message: str,
        context: Dict[str, Any]
    ) -> AsyncIterator[AgentEvent]:
        """
        Execute a workflow agent.

        Args:
            workflow_agent: Workflow agent document from MongoDB
            input_message: User input
            context: Variable context

        Yields:
            AgentEvent objects for streaming
        """
        pattern = workflow_agent["workflow_config"]["pattern"]

        if pattern == "chain":
            async for event in self._execute_chain(workflow_agent, input_message, context):
                yield event
        elif pattern == "parallel":
            async for event in self._execute_parallel(workflow_agent, input_message, context):
                yield event
        # ... other patterns
```

---

## UI Components

### New Components for Agent Workflows

```
frontend/src/components/agent/
├── workflow-wizard/
│   ├── PatternSelector.tsx       # Step 1: Choose pattern
│   ├── ChainConfigurator.tsx     # Configure chain
│   ├── ParallelConfigurator.tsx  # Configure parallel
│   ├── RouterConfigurator.tsx    # Configure router
│   ├── OrchestratorConfigurator.tsx
│   ├── EvaluatorConfigurator.tsx
│   ├── WorkflowTester.tsx        # Test workflow
│   └── WorkflowReview.tsx        # Review & save
├── AgentSelector.tsx             # Reusable agent picker
└── WorkflowVisualization.tsx     # Visual representation
```

### Agent Page Updates

```typescript
// /dashboard/agents/new/page.tsx

export default function NewAgentPage() {
  const [agentType, setAgentType] = useState<'simple' | 'workflow'>('simple')

  return (
    <div>
      {/* Type selector */}
      <Tabs value={agentType} onValueChange={setAgentType}>
        <TabsList>
          <TabsTrigger value="simple">Simple Agent</TabsTrigger>
          <TabsTrigger value="workflow">Workflow Agent</TabsTrigger>
        </TabsList>

        <TabsContent value="simple">
          {/* Existing simple agent wizard */}
          <SimpleAgentWizard />
        </TabsContent>

        <TabsContent value="workflow">
          {/* New workflow agent wizard */}
          <WorkflowAgentWizard />
        </TabsContent>
      </Tabs>
    </div>
  )
}
```

---

## Process Workflow Integration

### Agent Node in n8n-style Builder

The `/dashboard/workflows` builder should have an "Agent" node type:

```typescript
// Node types for process workflow builder
const nodeTypes = {
  // Triggers
  trigger_webhook: WebhookTriggerNode,
  trigger_schedule: ScheduleTriggerNode,
  trigger_manual: ManualTriggerNode,

  // Data
  node_http: HttpRequestNode,
  node_database: DatabaseNode,
  node_file: FileNode,

  // Logic
  node_if: IfNode,
  node_switch: SwitchNode,
  node_loop: LoopNode,

  // Transform
  node_code: CodeNode,
  node_filter: FilterNode,
  node_merge: MergeNode,

  // Agents (NEW)
  node_agent: AgentNode,  // Can be simple OR workflow agent

  // Integrations
  node_slack: SlackNode,
  node_email: EmailNode,
  // ...
}
```

### AgentNode Component

```typescript
function AgentNode({ data, selected }) {
  return (
    <BaseNode selected={selected} type="agent">
      <div className="node-header">
        <BotIcon className="h-4 w-4" />
        <span>{data.label || 'Agent'}</span>
      </div>

      <div className="node-content">
        {data.agentId ? (
          <div className="agent-info">
            <Badge variant={data.agentType === 'workflow' ? 'secondary' : 'default'}>
              {data.agentType === 'workflow' ? 'Workflow' : 'Simple'}
            </Badge>
            <span className="agent-name">{data.agentName}</span>
          </div>
        ) : (
          <span className="text-muted">Select an agent</span>
        )}
      </div>

      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
    </BaseNode>
  )
}
```

---

## Implementation Phases

### Phase 1: Backend Foundation (1 week)
1. Add fast-agent to requirements
2. Create `WorkflowExecutor` class
3. Implement Chain pattern (simplest)
4. Implement Parallel pattern
5. Add workflow_config to agent schema

### Phase 2: Workflow Agent Wizard (1 week)
1. Pattern selector component
2. Chain configurator
3. Parallel configurator
4. Workflow tester component
5. Integration with agent creation flow

### Phase 3: Router & Orchestrator (1 week)
1. Implement Router pattern
2. Implement Orchestrator pattern
3. Router configurator UI
4. Orchestrator configurator UI

### Phase 4: Process Workflow Integration (1 week)
1. Agent node type in workflow builder
2. Agent selector in node configuration
3. Data passing between agents and other nodes
4. Workflow execution with agent nodes

### Phase 5: Advanced Patterns (Optional)
1. Evaluator-Optimizer pattern
2. MAKER pattern for reliability
3. Agents-as-Tools pattern
4. Skills marketplace integration

---

## Summary

| Component | Location | Technology | Purpose |
|-----------|----------|------------|---------|
| Simple Agents | `/dashboard/agents` | Current runtime | Single agent execution |
| Workflow Agents | `/dashboard/agents` | Fast-agent | Multi-agent orchestration |
| Process Workflows | `/dashboard/workflows` | React Flow + Engine | n8n-style automation |
| Agent Nodes | Process Workflows | Combined | Use any agent type as a node |

**Key Insight:** Fast-agent is for **agent collaboration** (Chain, Parallel, Router, Orchestrator), while the n8n-style builder is for **process automation** where agents are just one type of node among many.
