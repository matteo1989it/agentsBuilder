'use client'

import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  ArrowRight,
  GitBranch,
  Network,
  Workflow,
  RefreshCw,
  Layers,
  Plus,
  X,
  GripVertical,
  Info
} from 'lucide-react'
import { apiClient } from '@/lib/api'
import type {
  WorkflowConfig,
  WorkflowPattern,
  ChainConfig,
  ParallelConfig,
  RouterConfig,
  OrchestratorConfig,
  EvaluatorOptimizerConfig,
  AgentsAsToolsConfig,
  Agent
} from '@/types'

interface WorkflowPatternSelectorProps {
  value?: WorkflowConfig
  onChange: (config: WorkflowConfig) => void
  orgId: string
  currentAgentId?: string  // Exclude this agent from selection
  className?: string
}

// Pattern metadata
const PATTERN_INFO: Record<WorkflowPattern, {
  name: string
  description: string
  icon: React.ReactNode
  minAgents: number
  example: string
}> = {
  chain: {
    name: 'Chain',
    description: 'Sequential execution: Each agent\'s output becomes the next agent\'s input',
    icon: <ArrowRight className="h-5 w-5" />,
    minAgents: 2,
    example: 'Researcher → Writer → Editor'
  },
  parallel: {
    name: 'Parallel',
    description: 'Fan-out/fan-in: Same input sent to multiple agents, results optionally aggregated',
    icon: <GitBranch className="h-5 w-5" />,
    minAgents: 2,
    example: 'Translate to French, German, Spanish simultaneously'
  },
  router: {
    name: 'Router',
    description: 'LLM decides which specialist agent should handle the request',
    icon: <Network className="h-5 w-5" />,
    minAgents: 2,
    example: 'Route to Support, Sales, or General agent based on intent'
  },
  orchestrator: {
    name: 'Orchestrator',
    description: 'LLM breaks down complex tasks into subtasks and coordinates agents',
    icon: <Workflow className="h-5 w-5" />,
    minAgents: 2,
    example: 'Research project: plan, delegate, synthesize'
  },
  evaluator_optimizer: {
    name: 'Evaluator-Optimizer',
    description: 'Generate-evaluate-refine loop until quality threshold is met',
    icon: <RefreshCw className="h-5 w-5" />,
    minAgents: 2,
    example: 'Write content, evaluate quality, refine until excellent'
  },
  agents_as_tools: {
    name: 'Agents as Tools',
    description: 'One coordinator agent orchestrates child agents as callable tools',
    icon: <Layers className="h-5 w-5" />,
    minAgents: 1,
    example: 'Manager agent delegates to specialist agents'
  }
}

const DEFAULT_CONFIGS: Record<WorkflowPattern, Partial<WorkflowConfig>> = {
  chain: {
    chain: { sequence: [], cumulative: false }
  },
  parallel: {
    parallel: { fan_out: [], include_request: true }
  },
  router: {
    router: { agents: [] }
  },
  orchestrator: {
    orchestrator: { agents: [], plan_type: 'full', plan_iterations: 5 }
  },
  evaluator_optimizer: {
    evaluator_optimizer: { generator: '', evaluator: '', min_rating: 'GOOD', max_refinements: 3 }
  },
  agents_as_tools: {
    agents_as_tools: { coordinator_instruction: '', child_agents: [], history_mode: 'fork', max_parallel: 10 }
  }
}

export function WorkflowPatternSelector({
  value,
  onChange,
  orgId,
  currentAgentId,
  className
}: WorkflowPatternSelectorProps) {
  const [selectedPattern, setSelectedPattern] = useState<WorkflowPattern | null>(
    value?.pattern || null
  )

  // Fetch available agents
  const { data: agents = [], isLoading: isLoadingAgents } = useQuery({
    queryKey: ['agents', orgId],
    queryFn: () => apiClient.getAgents(),
    staleTime: 60000
  })

  // Filter to only simple agents (not workflow agents), excluding current agent
  const availableAgents = agents.filter(
    (agent: Agent) => agent.type === 'simple' && agent._id !== currentAgentId
  )

  // Initialize config when pattern changes
  useEffect(() => {
    if (selectedPattern && !value?.pattern) {
      const defaultConfig = DEFAULT_CONFIGS[selectedPattern]
      onChange({
        pattern: selectedPattern,
        ...defaultConfig,
        timeout_seconds: 300
      } as WorkflowConfig)
    }
  }, [selectedPattern, value?.pattern, onChange])

  const handlePatternSelect = (pattern: WorkflowPattern) => {
    setSelectedPattern(pattern)
    const defaultConfig = DEFAULT_CONFIGS[pattern]
    onChange({
      pattern,
      ...defaultConfig,
      timeout_seconds: value?.timeout_seconds || 300
    } as WorkflowConfig)
  }

  const updateConfig = (updates: Partial<WorkflowConfig>) => {
    if (!value) return
    onChange({ ...value, ...updates })
  }

  return (
    <div className={className}>
      {/* Pattern Selection */}
      <div className="space-y-4">
        <Label className="text-base font-semibold">Select Workflow Pattern</Label>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          {(Object.keys(PATTERN_INFO) as WorkflowPattern[]).map((pattern) => {
            const info = PATTERN_INFO[pattern]
            const isSelected = selectedPattern === pattern
            return (
              <Card
                key={pattern}
                className={`cursor-pointer transition-all hover:border-primary/50 ${
                  isSelected ? 'border-primary bg-primary/5' : ''
                }`}
                onClick={() => handlePatternSelect(pattern)}
              >
                <CardContent className="p-4">
                  <div className="flex items-start gap-3">
                    <div className={`p-2 rounded-lg ${isSelected ? 'bg-primary text-primary-foreground' : 'bg-muted'}`}>
                      {info.icon}
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="font-medium text-sm">{info.name}</h4>
                      <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                        {info.description}
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )
          })}
        </div>
      </div>

      {/* Pattern Configuration */}
      {selectedPattern && value && (
        <div className="mt-6 space-y-6">
          {/* Pattern Info */}
          <div className="flex items-center gap-2 p-3 bg-muted rounded-lg">
            <Info className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm text-muted-foreground">
              Example: {PATTERN_INFO[selectedPattern].example}
            </span>
          </div>

          {/* Pattern-specific configuration */}
          {selectedPattern === 'chain' && (
            <ChainConfigForm
              config={value.chain || { sequence: [], cumulative: false }}
              agents={availableAgents}
              isLoading={isLoadingAgents}
              onChange={(chain) => updateConfig({ chain })}
            />
          )}

          {selectedPattern === 'parallel' && (
            <ParallelConfigForm
              config={value.parallel || { fan_out: [], include_request: true }}
              agents={availableAgents}
              isLoading={isLoadingAgents}
              onChange={(parallel) => updateConfig({ parallel })}
            />
          )}

          {selectedPattern === 'router' && (
            <RouterConfigForm
              config={value.router || { agents: [] }}
              agents={availableAgents}
              isLoading={isLoadingAgents}
              onChange={(router) => updateConfig({ router })}
            />
          )}

          {selectedPattern === 'orchestrator' && (
            <OrchestratorConfigForm
              config={value.orchestrator || { agents: [], plan_type: 'full', plan_iterations: 5 }}
              agents={availableAgents}
              isLoading={isLoadingAgents}
              onChange={(orchestrator) => updateConfig({ orchestrator })}
            />
          )}

          {selectedPattern === 'evaluator_optimizer' && (
            <EvaluatorOptimizerConfigForm
              config={value.evaluator_optimizer || { generator: '', evaluator: '', min_rating: 'GOOD', max_refinements: 3 }}
              agents={availableAgents}
              isLoading={isLoadingAgents}
              onChange={(evaluator_optimizer) => updateConfig({ evaluator_optimizer })}
            />
          )}

          {selectedPattern === 'agents_as_tools' && (
            <AgentsAsToolsConfigForm
              config={value.agents_as_tools || { coordinator_instruction: '', child_agents: [], history_mode: 'fork', max_parallel: 10 }}
              agents={availableAgents}
              isLoading={isLoadingAgents}
              onChange={(agents_as_tools) => updateConfig({ agents_as_tools })}
            />
          )}

          {/* Common Settings */}
          <div className="pt-4 border-t">
            <Label className="text-sm font-medium">Timeout (seconds)</Label>
            <Input
              type="number"
              min={30}
              max={600}
              value={value.timeout_seconds || 300}
              onChange={(e) => updateConfig({ timeout_seconds: parseInt(e.target.value) || 300 })}
              className="w-32 mt-2"
            />
            <p className="text-xs text-muted-foreground mt-1">
              Maximum execution time for the workflow (30-600 seconds)
            </p>
          </div>
        </div>
      )}
    </div>
  )
}

// =============================================================================
// Pattern-specific Configuration Forms
// =============================================================================

interface AgentSelectorProps {
  agents: Agent[]
  isLoading: boolean
  selectedIds: string[]
  onChange: (ids: string[]) => void
  multiple?: boolean
  label: string
  description?: string
}

function AgentSelector({ agents, isLoading, selectedIds, onChange, multiple = true, label, description }: AgentSelectorProps) {
  const addAgent = (agentId: string) => {
    if (multiple) {
      if (!selectedIds.includes(agentId)) {
        onChange([...selectedIds, agentId])
      }
    } else {
      onChange([agentId])
    }
  }

  const removeAgent = (agentId: string) => {
    onChange(selectedIds.filter(id => id !== agentId))
  }

  const moveAgent = (index: number, direction: 'up' | 'down') => {
    const newIds = [...selectedIds]
    const newIndex = direction === 'up' ? index - 1 : index + 1
    if (newIndex < 0 || newIndex >= newIds.length) return
    [newIds[index], newIds[newIndex]] = [newIds[newIndex], newIds[index]]
    onChange(newIds)
  }

  return (
    <div className="space-y-3">
      <div>
        <Label className="text-sm font-medium">{label}</Label>
        {description && <p className="text-xs text-muted-foreground">{description}</p>}
      </div>

      {/* Selected agents */}
      {selectedIds.length > 0 && (
        <div className="space-y-2">
          {selectedIds.map((agentId, index) => {
            const agent = agents.find(a => a._id === agentId)
            return (
              <div
                key={agentId}
                className="flex items-center gap-2 p-2 bg-muted rounded-lg"
              >
                {multiple && (
                  <div className="flex flex-col">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-4 w-4 p-0"
                      onClick={() => moveAgent(index, 'up')}
                      disabled={index === 0}
                    >
                      <GripVertical className="h-3 w-3" />
                    </Button>
                  </div>
                )}
                <Badge variant="outline" className="flex-1">
                  {multiple && <span className="mr-2 text-muted-foreground">{index + 1}.</span>}
                  {agent?.name || agentId}
                </Badge>
                <Button
                  variant="ghost"
                  size="sm"
                  className="h-6 w-6 p-0"
                  onClick={() => removeAgent(agentId)}
                >
                  <X className="h-3 w-3" />
                </Button>
              </div>
            )
          })}
        </div>
      )}

      {/* Add agent */}
      <Select onValueChange={addAgent} value="">
        <SelectTrigger className="w-full">
          <SelectValue placeholder={isLoading ? 'Loading agents...' : 'Add agent...'} />
        </SelectTrigger>
        <SelectContent>
          {agents
            .filter(agent => !selectedIds.includes(agent._id))
            .map(agent => (
              <SelectItem key={agent._id} value={agent._id}>
                {agent.name}
              </SelectItem>
            ))}
          {agents.filter(agent => !selectedIds.includes(agent._id)).length === 0 && (
            <SelectItem value="" disabled>
              No more agents available
            </SelectItem>
          )}
        </SelectContent>
      </Select>
    </div>
  )
}

function ChainConfigForm({
  config,
  agents,
  isLoading,
  onChange
}: {
  config: ChainConfig
  agents: Agent[]
  isLoading: boolean
  onChange: (config: ChainConfig) => void
}) {
  return (
    <div className="space-y-4">
      <AgentSelector
        agents={agents}
        isLoading={isLoading}
        selectedIds={config.sequence}
        onChange={(sequence) => onChange({ ...config, sequence })}
        label="Agent Sequence"
        description="Agents execute in order. Each agent's output becomes the next agent's input."
      />

      <div className="flex items-center gap-2">
        <Switch
          id="cumulative"
          checked={config.cumulative}
          onCheckedChange={(cumulative) => onChange({ ...config, cumulative })}
        />
        <Label htmlFor="cumulative" className="text-sm">
          Cumulative mode
          <span className="text-xs text-muted-foreground ml-2">
            (Each agent sees all previous outputs, not just the last one)
          </span>
        </Label>
      </div>
    </div>
  )
}

function ParallelConfigForm({
  config,
  agents,
  isLoading,
  onChange
}: {
  config: ParallelConfig
  agents: Agent[]
  isLoading: boolean
  onChange: (config: ParallelConfig) => void
}) {
  return (
    <div className="space-y-4">
      <AgentSelector
        agents={agents}
        isLoading={isLoading}
        selectedIds={config.fan_out}
        onChange={(fan_out) => onChange({ ...config, fan_out })}
        label="Parallel Agents (Fan-Out)"
        description="These agents will all receive the same input and execute simultaneously."
      />

      <div>
        <Label className="text-sm font-medium">Aggregator Agent (Fan-In)</Label>
        <p className="text-xs text-muted-foreground mb-2">
          Optional: This agent will combine the results from all parallel agents.
        </p>
        <Select
          value={config.fan_in || ''}
          onValueChange={(fan_in) => onChange({ ...config, fan_in: fan_in || undefined })}
        >
          <SelectTrigger>
            <SelectValue placeholder="Select aggregator (optional)" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="">No aggregator</SelectItem>
            {agents
              .filter(agent => !config.fan_out.includes(agent._id))
              .map(agent => (
                <SelectItem key={agent._id} value={agent._id}>
                  {agent.name}
                </SelectItem>
              ))}
          </SelectContent>
        </Select>
      </div>

      <div className="flex items-center gap-2">
        <Switch
          id="include_request"
          checked={config.include_request}
          onCheckedChange={(include_request) => onChange({ ...config, include_request })}
        />
        <Label htmlFor="include_request" className="text-sm">
          Include original request in aggregation
        </Label>
      </div>
    </div>
  )
}

function RouterConfigForm({
  config,
  agents,
  isLoading,
  onChange
}: {
  config: RouterConfig
  agents: Agent[]
  isLoading: boolean
  onChange: (config: RouterConfig) => void
}) {
  return (
    <div className="space-y-4">
      <AgentSelector
        agents={agents}
        isLoading={isLoading}
        selectedIds={config.agents}
        onChange={(routerAgents) => onChange({ ...config, agents: routerAgents })}
        label="Available Agents"
        description="The router will decide which of these agents should handle each request."
      />

      <div>
        <Label className="text-sm font-medium">Routing Instruction</Label>
        <p className="text-xs text-muted-foreground mb-2">
          Custom instruction to guide the routing decision (optional).
        </p>
        <Textarea
          value={config.routing_instruction || ''}
          onChange={(e) => onChange({ ...config, routing_instruction: e.target.value || undefined })}
          placeholder="e.g., Route technical questions to the support agent, sales inquiries to the sales agent..."
          rows={3}
        />
      </div>
    </div>
  )
}

function OrchestratorConfigForm({
  config,
  agents,
  isLoading,
  onChange
}: {
  config: OrchestratorConfig
  agents: Agent[]
  isLoading: boolean
  onChange: (config: OrchestratorConfig) => void
}) {
  return (
    <div className="space-y-4">
      <AgentSelector
        agents={agents}
        isLoading={isLoading}
        selectedIds={config.agents}
        onChange={(orchAgents) => onChange({ ...config, agents: orchAgents })}
        label="Available Agents"
        description="The orchestrator will assign tasks to these agents based on their capabilities."
      />

      <div>
        <Label className="text-sm font-medium">Planning Type</Label>
        <Select
          value={config.plan_type}
          onValueChange={(plan_type: 'full' | 'iterative') => onChange({ ...config, plan_type })}
        >
          <SelectTrigger className="w-48 mt-2">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="full">Full Plan</SelectItem>
            <SelectItem value="iterative">Iterative</SelectItem>
          </SelectContent>
        </Select>
        <p className="text-xs text-muted-foreground mt-1">
          Full: Plan all steps upfront. Iterative: Plan and adjust as execution progresses.
        </p>
      </div>

      <div>
        <Label className="text-sm font-medium">Max Planning Iterations</Label>
        <Input
          type="number"
          min={1}
          max={20}
          value={config.plan_iterations}
          onChange={(e) => onChange({ ...config, plan_iterations: parseInt(e.target.value) || 5 })}
          className="w-24 mt-2"
        />
      </div>

      <div>
        <Label className="text-sm font-medium">Orchestrator Instruction</Label>
        <Textarea
          value={config.instruction || ''}
          onChange={(e) => onChange({ ...config, instruction: e.target.value || undefined })}
          placeholder="Custom instruction for task decomposition and coordination..."
          rows={3}
          className="mt-2"
        />
      </div>
    </div>
  )
}

function EvaluatorOptimizerConfigForm({
  config,
  agents,
  isLoading,
  onChange
}: {
  config: EvaluatorOptimizerConfig
  agents: Agent[]
  isLoading: boolean
  onChange: (config: EvaluatorOptimizerConfig) => void
}) {
  return (
    <div className="space-y-4">
      <div>
        <Label className="text-sm font-medium">Generator Agent</Label>
        <p className="text-xs text-muted-foreground mb-2">
          This agent creates and refines content.
        </p>
        <Select
          value={config.generator}
          onValueChange={(generator) => onChange({ ...config, generator })}
        >
          <SelectTrigger>
            <SelectValue placeholder="Select generator agent" />
          </SelectTrigger>
          <SelectContent>
            {agents.map(agent => (
              <SelectItem key={agent._id} value={agent._id}>
                {agent.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div>
        <Label className="text-sm font-medium">Evaluator Agent</Label>
        <p className="text-xs text-muted-foreground mb-2">
          This agent evaluates quality and provides feedback.
        </p>
        <Select
          value={config.evaluator}
          onValueChange={(evaluator) => onChange({ ...config, evaluator })}
        >
          <SelectTrigger>
            <SelectValue placeholder="Select evaluator agent" />
          </SelectTrigger>
          <SelectContent>
            {agents.map(agent => (
              <SelectItem key={agent._id} value={agent._id}>
                {agent.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div>
        <Label className="text-sm font-medium">Minimum Quality Rating</Label>
        <Select
          value={config.min_rating}
          onValueChange={(min_rating: 'ACCEPTABLE' | 'GOOD' | 'EXCELLENT') => onChange({ ...config, min_rating })}
        >
          <SelectTrigger className="w-48 mt-2">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="ACCEPTABLE">Acceptable</SelectItem>
            <SelectItem value="GOOD">Good</SelectItem>
            <SelectItem value="EXCELLENT">Excellent</SelectItem>
          </SelectContent>
        </Select>
        <p className="text-xs text-muted-foreground mt-1">
          Loop continues until this rating is achieved or max refinements reached.
        </p>
      </div>

      <div>
        <Label className="text-sm font-medium">Max Refinement Iterations</Label>
        <Input
          type="number"
          min={1}
          max={10}
          value={config.max_refinements}
          onChange={(e) => onChange({ ...config, max_refinements: parseInt(e.target.value) || 3 })}
          className="w-24 mt-2"
        />
      </div>

      <div>
        <Label className="text-sm font-medium">Refinement Instruction</Label>
        <Textarea
          value={config.refinement_instruction || ''}
          onChange={(e) => onChange({ ...config, refinement_instruction: e.target.value || undefined })}
          placeholder="Custom guidance for how to refine content based on feedback..."
          rows={3}
          className="mt-2"
        />
      </div>
    </div>
  )
}

function AgentsAsToolsConfigForm({
  config,
  agents,
  isLoading,
  onChange
}: {
  config: AgentsAsToolsConfig
  agents: Agent[]
  isLoading: boolean
  onChange: (config: AgentsAsToolsConfig) => void
}) {
  return (
    <div className="space-y-4">
      <div>
        <Label className="text-sm font-medium">Coordinator Instruction</Label>
        <p className="text-xs text-muted-foreground mb-2">
          Instruction for the coordinator agent that orchestrates the child agents.
        </p>
        <Textarea
          value={config.coordinator_instruction}
          onChange={(e) => onChange({ ...config, coordinator_instruction: e.target.value })}
          placeholder="You are a project manager who coordinates specialist agents to complete tasks..."
          rows={4}
        />
      </div>

      <AgentSelector
        agents={agents}
        isLoading={isLoading}
        selectedIds={config.child_agents}
        onChange={(child_agents) => onChange({ ...config, child_agents })}
        label="Child Agents (Tools)"
        description="These agents will be exposed as callable tools to the coordinator."
      />

      <div>
        <Label className="text-sm font-medium">History Mode</Label>
        <Select
          value={config.history_mode}
          onValueChange={(history_mode: 'scratch' | 'fork' | 'fork_and_merge') => onChange({ ...config, history_mode })}
        >
          <SelectTrigger className="w-48 mt-2">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="scratch">Scratch</SelectItem>
            <SelectItem value="fork">Fork</SelectItem>
            <SelectItem value="fork_and_merge">Fork & Merge</SelectItem>
          </SelectContent>
        </Select>
        <p className="text-xs text-muted-foreground mt-1">
          How child agents handle conversation history.
        </p>
      </div>

      <div>
        <Label className="text-sm font-medium">Max Parallel Tool Calls</Label>
        <Input
          type="number"
          min={1}
          max={20}
          value={config.max_parallel}
          onChange={(e) => onChange({ ...config, max_parallel: parseInt(e.target.value) || 10 })}
          className="w-24 mt-2"
        />
      </div>
    </div>
  )
}

export default WorkflowPatternSelector
