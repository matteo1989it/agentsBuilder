/**
 * Agent Node Configuration Component
 *
 * Allows users to configure an Agent node:
 * - Select which agent to use (Simple or Workflow)
 * - Configure input mapping
 * - Set execution options (streaming, timeout)
 * - Configure output variables
 */

import { useState, useEffect, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Bot, Loader2, Workflow, Zap, Clock, Variable, ChevronDown, ChevronRight, Info } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card } from '@/components/ui/card'
import { Switch } from '@/components/ui/switch'
import { Badge } from '@/components/ui/badge'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { apiClient } from '@/lib/api'
import type { Agent, WorkflowPattern } from '@/types'

interface AgentNodeConfigProps {
  nodeId: string
  data: any
  onChange: (nodeId: string, data: any) => void
}

// Pattern display info
const PATTERN_INFO: Record<WorkflowPattern, { name: string; description: string }> = {
  chain: { name: 'Chain', description: 'Sequential agent execution' },
  parallel: { name: 'Parallel', description: 'Fan-out/fan-in pattern' },
  router: { name: 'Router', description: 'LLM-based routing' },
  orchestrator: { name: 'Orchestrator', description: 'Task decomposition' },
  evaluator_optimizer: { name: 'Evaluator-Optimizer', description: 'Generate-evaluate-refine' },
  agents_as_tools: { name: 'Agents as Tools', description: 'Hierarchical orchestration' },
}

export function AgentNodeConfig({ nodeId, data, onChange }: AgentNodeConfigProps) {
  // Form state
  const [selectedAgentId, setSelectedAgentId] = useState(data.agentId || '')
  const [timeout, setTimeout] = useState(data.timeout || 60)
  const [outputVariable, setOutputVariable] = useState(data.outputVariable || '')
  const [streaming, setStreaming] = useState(data.streaming ?? true)
  const [includeIntermediateOutputs, setIncludeIntermediateOutputs] = useState(
    data.includeIntermediateOutputs ?? false
  )
  const [inputMapping, setInputMapping] = useState(data.inputMapping || '')

  // UI state
  const [advancedOpen, setAdvancedOpen] = useState(false)
  const [inputMappingOpen, setInputMappingOpen] = useState(false)

  // Fetch agents
  const { data: agents = [], isLoading } = useQuery({
    queryKey: ['agents'],
    queryFn: () => apiClient.getAgents(),
    staleTime: 60000,
  })

  // Group agents by type
  const groupedAgents = useMemo(() => {
    const simple: Agent[] = []
    const workflow: Agent[] = []

    agents.forEach((agent: Agent) => {
      if (agent.type === 'workflow') {
        workflow.push(agent)
      } else {
        simple.push(agent)
      }
    })

    return { simple, workflow }
  }, [agents])

  // Get selected agent details
  const selectedAgent = useMemo(() => {
    return agents.find((a: Agent) => a._id === selectedAgentId)
  }, [agents, selectedAgentId])

  const isWorkflowAgent = selectedAgent?.type === 'workflow'
  const workflowPattern = selectedAgent?.workflow_config?.pattern

  // Auto-save on change
  useEffect(() => {
    if (selectedAgentId) {
      const agent = agents.find((a: Agent) => a._id === selectedAgentId)
      onChange(nodeId, {
        ...data,
        agentId: selectedAgentId,
        agentName: agent?.name || 'Unknown',
        agentType: agent?.type || 'simple',
        workflowPattern: agent?.workflow_config?.pattern,
        timeout,
        outputVariable,
        streaming,
        includeIntermediateOutputs,
        inputMapping,
      })
    }
  }, [selectedAgentId, timeout, outputVariable, streaming, includeIntermediateOutputs, inputMapping])

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center gap-2 pb-2 border-b">
        <Bot className="h-5 w-5 text-blue-600" />
        <h3 className="font-semibold">Agent Configuration</h3>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-8">
          <Loader2 className="h-5 w-5 animate-spin mr-2" />
          <span className="text-sm text-muted-foreground">Loading agents...</span>
        </div>
      ) : (
        <>
          {/* Agent Selection */}
          <div className="space-y-2">
            <Label>Select Agent</Label>
            <Select value={selectedAgentId} onValueChange={setSelectedAgentId}>
              <SelectTrigger>
                <SelectValue placeholder="Choose an agent..." />
              </SelectTrigger>
              <SelectContent>
                {/* Simple Agents Group */}
                {groupedAgents.simple.length > 0 && (
                  <SelectGroup>
                    <SelectLabel className="flex items-center gap-1">
                      <Zap className="h-3 w-3" />
                      Simple Agents
                    </SelectLabel>
                    {groupedAgents.simple.map((agent) => (
                      <SelectItem key={agent._id} value={agent._id}>
                        <div className="flex items-center gap-2">
                          <span>{agent.name}</span>
                          <Badge variant="secondary" className="text-[10px] px-1 py-0">
                            Simple
                          </Badge>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectGroup>
                )}

                {/* Workflow Agents Group */}
                {groupedAgents.workflow.length > 0 && (
                  <SelectGroup>
                    <SelectLabel className="flex items-center gap-1">
                      <Workflow className="h-3 w-3" />
                      Workflow Agents
                    </SelectLabel>
                    {groupedAgents.workflow.map((agent) => (
                      <SelectItem key={agent._id} value={agent._id}>
                        <div className="flex items-center gap-2">
                          <span>{agent.name}</span>
                          <Badge variant="outline" className="text-[10px] px-1 py-0 border-purple-300 text-purple-600">
                            {agent.workflow_config?.pattern
                              ? PATTERN_INFO[agent.workflow_config.pattern as WorkflowPattern]?.name
                              : 'Workflow'}
                          </Badge>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectGroup>
                )}

                {agents.length === 0 && (
                  <SelectItem value="" disabled>
                    No agents available
                  </SelectItem>
                )}
              </SelectContent>
            </Select>
          </div>

          {/* Selected Agent Info */}
          {selectedAgent && (
            <Card className="p-3 bg-muted/50">
              <div className="flex items-start gap-2">
                <Bot className={`h-4 w-4 mt-0.5 ${isWorkflowAgent ? 'text-purple-600' : 'text-blue-600'}`} />
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-sm">{selectedAgent.name}</div>
                  {selectedAgent.description && (
                    <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">
                      {selectedAgent.description}
                    </p>
                  )}
                  <div className="flex items-center gap-1.5 mt-1.5">
                    <Badge
                      variant={isWorkflowAgent ? 'outline' : 'secondary'}
                      className={`text-[10px] ${isWorkflowAgent ? 'border-purple-300 text-purple-600' : ''}`}
                    >
                      {isWorkflowAgent ? 'Workflow' : 'Simple'}
                    </Badge>
                    {workflowPattern && (
                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Badge variant="outline" className="text-[10px]">
                              {PATTERN_INFO[workflowPattern as WorkflowPattern]?.name || workflowPattern}
                            </Badge>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>{PATTERN_INFO[workflowPattern as WorkflowPattern]?.description}</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>
                    )}
                    <Badge variant="outline" className="text-[10px]">
                      {selectedAgent.model_config?.model || 'Default Model'}
                    </Badge>
                  </div>
                </div>
              </div>
            </Card>
          )}

          {/* Execution Options */}
          <div className="space-y-3 pt-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Zap className="h-4 w-4 text-muted-foreground" />
                <Label htmlFor="streaming" className="text-sm cursor-pointer">
                  Streaming Response
                </Label>
              </div>
              <Switch
                id="streaming"
                checked={streaming}
                onCheckedChange={setStreaming}
              />
            </div>
            <p className="text-xs text-muted-foreground ml-6">
              Stream tokens as they're generated for real-time output
            </p>
          </div>

          {/* Workflow-specific options */}
          {isWorkflowAgent && (
            <div className="space-y-3 pt-2 border-t">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Workflow className="h-4 w-4 text-muted-foreground" />
                  <Label htmlFor="intermediate" className="text-sm cursor-pointer">
                    Include Intermediate Outputs
                  </Label>
                </div>
                <Switch
                  id="intermediate"
                  checked={includeIntermediateOutputs}
                  onCheckedChange={setIncludeIntermediateOutputs}
                />
              </div>
              <p className="text-xs text-muted-foreground ml-6">
                Include outputs from each workflow step, not just the final result
              </p>
            </div>
          )}

          {/* Input Mapping Section */}
          <Collapsible open={inputMappingOpen} onOpenChange={setInputMappingOpen}>
            <CollapsibleTrigger className="flex items-center gap-2 w-full py-2 hover:bg-muted/50 rounded-md px-2 -mx-2">
              {inputMappingOpen ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
              <Variable className="h-4 w-4 text-muted-foreground" />
              <span className="text-sm font-medium">Input Mapping</span>
            </CollapsibleTrigger>
            <CollapsibleContent className="pt-2 space-y-2">
              <Textarea
                placeholder={`Map workflow variables to agent input:
message: {{previous_node.output}}
context: {{workflow.context}}
user_data: {{trigger.payload}}`}
                value={inputMapping}
                onChange={(e) => setInputMapping(e.target.value)}
                rows={4}
                className="font-mono text-xs"
              />
              <p className="text-xs text-muted-foreground">
                Use <code className="bg-muted px-1 rounded">{'{{variable}}'}</code> syntax to reference workflow data
              </p>
            </CollapsibleContent>
          </Collapsible>

          {/* Advanced Settings */}
          <Collapsible open={advancedOpen} onOpenChange={setAdvancedOpen}>
            <CollapsibleTrigger className="flex items-center gap-2 w-full py-2 hover:bg-muted/50 rounded-md px-2 -mx-2">
              {advancedOpen ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
              <Clock className="h-4 w-4 text-muted-foreground" />
              <span className="text-sm font-medium">Advanced Settings</span>
            </CollapsibleTrigger>
            <CollapsibleContent className="pt-2 space-y-4">
              {/* Timeout */}
              <div className="space-y-2">
                <Label>Timeout (seconds)</Label>
                <Input
                  type="number"
                  min="5"
                  max="600"
                  value={timeout}
                  onChange={(e) => setTimeout(Number(e.target.value))}
                />
                <p className="text-xs text-muted-foreground">
                  Maximum execution time (5-600 seconds)
                </p>
              </div>

              {/* Output Variable */}
              <div className="space-y-2">
                <Label>Output Variable</Label>
                <Input
                  placeholder="e.g., agent_response"
                  value={outputVariable}
                  onChange={(e) => setOutputVariable(e.target.value)}
                />
                <p className="text-xs text-muted-foreground">
                  Store output in this variable for use in subsequent nodes
                </p>
              </div>
            </CollapsibleContent>
          </Collapsible>

          {/* Info Box */}
          {!selectedAgentId && (
            <div className="flex items-start gap-2 p-3 bg-blue-50 rounded-lg border border-blue-100">
              <Info className="h-4 w-4 text-blue-500 mt-0.5 shrink-0" />
              <p className="text-xs text-blue-700">
                Select an agent to configure this node. You can use both Simple agents (single AI)
                and Workflow agents (multi-agent patterns like Chain, Parallel, Router, etc.)
              </p>
            </div>
          )}
        </>
      )}
    </div>
  )
}
