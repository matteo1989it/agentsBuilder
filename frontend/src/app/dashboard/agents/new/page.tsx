'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { ArrowLeft, Save, Loader2, Sparkles } from 'lucide-react'
import Link from 'next/link'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardFooter, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { PromptEditor } from '@/components/editor/prompt-editor'
import { WizardProgress } from '@/components/ui/wizard-progress'
import { VariableManager } from '@/components/editor/VariableManager'
import { EnhancedSystemPrompt } from '@/components/editor/EnhancedSystemPrompt'
import { MCPToolSelector } from '@/components/agent/mcp-tool-selector'
import { LiteLLMModelSelector } from '@/components/agent/litellm-model-selector'
import { WorkflowPatternSelector } from '@/components/agent/workflow-pattern-selector'
import { AgentTemplateSelector, AgentTemplate, AGENT_TEMPLATES } from '@/components/agent/agent-templates'
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import { apiClient } from '@/lib/api'
import type { CreateAgentRequest, ModelConfig, ToolConfig, MemoryConfig, ToolUseConfig, WorkflowConfig } from '@/types'

export default function NewAgentPage() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [agentId] = useState<string | undefined>(undefined)
  // Wizard steps: mapping of step keys to UI sections - workflow step added when type is 'workflow'
  const [step, setStep] = useState<number>(0)

  // Template state
  const [selectedTemplate, setSelectedTemplate] = useState<AgentTemplate | null>(null)

  // Form state
  const [name, setName] = useState('')
  const [type, setType] = useState<'simple' | 'workflow'>('simple')
  const [workflowConfig, setWorkflowConfig] = useState<WorkflowConfig | undefined>(undefined)

  // Dynamic step keys based on type - template is always the first step
  const STEP_KEYS = type === 'workflow'
    ? ['template','basic','workflow','model','tools','memory','variables'] as const
    : ['template','basic','prompt','model','tools','memory','variables'] as const

  // Handle template selection
  const handleTemplateSelect = (template: AgentTemplate) => {
    setSelectedTemplate(template)

    // If not blank template, populate fields
    if (template.id !== 'blank') {
      setName(template.name)
      setSystemPrompt(template.systemPrompt)
      setModel(template.suggestedModel)
    }

    // Auto-advance to next step
    setStep(1)
  }

  const [systemPrompt, setSystemPrompt] = useState(
    `You are a helpful AI assistant.

    Your role is to assist users with their questions and tasks.

    Guidelines:
    1. Be helpful and informative
    2. Ask clarifying questions when needed
    3. Provide accurate information
    4. Be concise but thorough`
  )

  // Model configuration
  const [provider, setProvider] = useState('openai')
  const [model, setModel] = useState('gpt-4-turbo')
  const [temperature, setTemperature] = useState('0.7')
  const [maxTokens, setMaxTokens] = useState('')

  // Tools and variables
  const [tools, setTools] = useState<ToolConfig[]>([])
  const [toolUseEnabled, setToolUseEnabled] = useState(true)
  const [toolAllowlist, setToolAllowlist] = useState<string[]>([])
  const [requiredVars, setRequiredVars] = useState<string[]>(['name'])
  const [optionalVars, setOptionalVars] = useState<string[]>([])
  const [newVar, setNewVar] = useState('')

  // Memory settings
  const [memoryStrategy, setMemoryStrategy] = useState<'window' | 'summary'>('window')
  const [memoryWindowSize, setMemoryWindowSize] = useState('10')
  const [includeSystemPrompt, setIncludeSystemPrompt] = useState(true)

  // RAG settings
  const [ragEnabled, setRagEnabled] = useState(false)

  const handleAddRequiredVar = () => {
    if (newVar && !requiredVars.includes(newVar)) {
      setRequiredVars([...requiredVars, newVar])
      setNewVar('')
    }
  }

  const handleRemoveRequiredVar = (varName: string) => {
    setRequiredVars(requiredVars.filter((v) => v !== varName))
  }

  // Create agent mutation
  const createAgentMutation = useMutation({
    mutationFn: (data: CreateAgentRequest) => apiClient.createAgent(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
      router.push('/dashboard/agents')
    },
    onError: (err: any) => {
      setError(err.message || 'Failed to create agent')
      setIsSaving(false)
    },
  })

  const handleSave = async () => {
    setIsSaving(true)
    setError(null)

    try {
      const modelConfig: ModelConfig = {
        provider,
        model,
        temperature: parseFloat(temperature),
        ...(maxTokens && { max_tokens: parseInt(maxTokens) }),
      }

      // Get org_id from environment (for MVP)
      // In production, this would come from user's organization
      const orgId = process.env.NEXT_PUBLIC_DEFAULT_ORG_ID || 'default-org'

      const agentData: CreateAgentRequest = {
        org_id: orgId,
        name,
        type,
        system_prompt_template: systemPrompt,
        model_config: modelConfig,
        tools,
        tool_use_config: {
          enabled: toolUseEnabled,
          allowlist: toolAllowlist,
        },
        memory_config: {
          strategy: memoryStrategy,
          window_size: parseInt(memoryWindowSize) || 10,
          include_system: includeSystemPrompt,
        },
        rag_enabled: ragEnabled,
        required_user_variables: requiredVars,
        optional_user_variables: optionalVars,
        ...(type === 'workflow' && workflowConfig && { workflow_config: workflowConfig }),
      }

      await createAgentMutation.mutateAsync(agentData)
    } catch (error) {
      console.error('Failed to create agent:', error)
      // Error is handled in onError
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Link href="/dashboard/agents">
            <Button variant="ghost" size="icon">
              <ArrowLeft className="h-4 w-4" />
            </Button>
          </Link>
          <div>
            <h1 className="text-3xl font-bold">Create Agent</h1>
            <p className="text-muted-foreground mt-1">
              Configure your AI agent
            </p>
          </div>
        </div>
        <Button onClick={handleSave} disabled={isSaving || !name}>
          {isSaving ? (
            <>
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              Saving...
            </>
          ) : (
            <>
              <Save className="h-4 w-4 mr-2" />
              Save Agent
            </>
          )}
        </Button>
      </div>
      {/* Progress bar (always visible) with navigation controls */}
      <div className="w-full my-2">
        <div className="flex items-center justify-between">
          <div className="flex gap-2">
            <button onClick={() => setStep((s) => Math.max(0, s - 1))} className="px-3 py-1.5 border rounded-md text-sm">Back</button>
            <button onClick={() => setStep((s) => Math.min(STEP_KEYS.length - 1, s + 1))} className="px-3 py-1.5 border rounded-md text-sm">Next</button>
          </div>
          <WizardProgress current={step} total={STEP_KEYS.length} />
        </div>
      </div>

      {/* Error message */}
      {error && (
        <Card className="border-destructive">
          <CardContent className="p-4">
            <p className="text-sm text-destructive">{error}</p>
          </CardContent>
        </Card>
      )}

  <Tabs value={STEP_KEYS[step]} onValueChange={(v) => {
    const idx = (STEP_KEYS as any).indexOf(v)
    if (idx >= 0) setStep(idx)
  }} className="space-y-4">
        <TabsList>
          <TabsTrigger value="template">
            <Sparkles className="h-4 w-4 mr-1" />
            Template
          </TabsTrigger>
          <TabsTrigger value="basic">Basic Info</TabsTrigger>
          {type === 'workflow' ? (
            <TabsTrigger value="workflow">Workflow Config</TabsTrigger>
          ) : (
            <TabsTrigger value="prompt">System Prompt</TabsTrigger>
          )}
          <TabsTrigger value="model">Model Config</TabsTrigger>
          <TabsTrigger value="tools">Tools</TabsTrigger>
          <TabsTrigger value="memory">Memory & Tool Controls</TabsTrigger>
          <TabsTrigger value="variables">Variables</TabsTrigger>
        </TabsList>

        {/* Template Selection Tab */}
        <TabsContent value="template">
          <Card>
            <CardHeader>
              <CardTitle>Choose a Template</CardTitle>
              <CardDescription>
                Start with a pre-configured template or create from scratch. Templates provide optimized system prompts and settings for common use cases.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <AgentTemplateSelector
                onSelect={handleTemplateSelect}
                selectedId={selectedTemplate?.id}
              />
            </CardContent>
            <CardFooter className="flex justify-between items-center p-4 mt-2">
              <span className="text-sm text-muted-foreground">Step {step + 1} of {STEP_KEYS.length}</span>
              <div className="flex gap-2">
                <Button variant="ghost" size="sm" disabled>Back</Button>
                <Button variant="outline" size="sm" onClick={() => setStep(1)}>Skip Template</Button>
              </div>
            </CardFooter>
          </Card>
        </TabsContent>

        {/* Basic Info Tab */}
        <TabsContent value="basic">
          <Card>
            <CardHeader>
              <CardTitle>Basic Information</CardTitle>
              <CardDescription>
                Configure the basic details of your agent
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">Agent Name *</Label>
                <Input
                  id="name"
                  placeholder="My Awesome Agent"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
                <p className="text-xs text-muted-foreground">
                  A descriptive name for your agent
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="type">Agent Type</Label>
                <div className="relative">
                  <Select value={type} onValueChange={(v) => {
                    setType(v as 'simple' | 'workflow')
                    setStep(0) // Reset to first step when changing type
                    if (v === 'simple') {
                      setWorkflowConfig(undefined)
                    }
                  }}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="simple">Simple Agent</SelectItem>
                      <SelectItem value="workflow">Multi-Agent Workflow</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <p className="text-xs text-muted-foreground">
                  Simple agents work independently. Workflows orchestrate multiple agents using various patterns (chain, parallel, router, etc.).
                </p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

         {/* System Prompt Tab */}
         <TabsContent value="prompt">
            <div className="space-y-6">
             {/* Prompt Editor */}
             <Card>
               <CardHeader>
                 <CardTitle>System Prompt</CardTitle>
                 <CardDescription>
                   Define your agent's behavior and personality. Use {'{{'} and {'}}'}  for variables.
                 </CardDescription>
               </CardHeader>
               <CardContent>
                 <PromptEditor
                   value={systemPrompt}
                   onChange={setSystemPrompt}
                   height="400px"
                 />
               </CardContent>
               <CardFooter className="flex justify-between items-center p-4 mt-2">
                <span className="text-sm text-muted-foreground">Step {step+1} of {STEP_KEYS.length}</span>
                <div className="flex gap-2">
                  <Button variant="ghost" size="sm" onClick={() => setStep((s) => Math.max(0, s-1))} disabled={step === 0}>Back</Button>
                  <Button variant="outline" size="sm" onClick={() => setStep((s) => Math.min(STEP_KEYS.length-1, s+1))}>Next</Button>
                </div>
              </CardFooter>
             </Card>

              {/* Variable Manager */}
              <VariableManager
                systemPrompt={systemPrompt}
                onChange={setSystemPrompt}
              />
              
            </div>
          </TabsContent>

        {/* Workflow Configuration Tab (only for workflow type) */}
        <TabsContent value="workflow">
          <Card>
            <CardHeader>
              <CardTitle>Workflow Configuration</CardTitle>
              <CardDescription>
                Select a workflow pattern and configure how agents collaborate to complete tasks.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <WorkflowPatternSelector
                value={workflowConfig}
                onChange={setWorkflowConfig}
                orgId={process.env.NEXT_PUBLIC_DEFAULT_ORG_ID || 'default-org'}
              />
            </CardContent>
            <CardFooter className="flex justify-between items-center p-4">
              <span className="text-sm text-muted-foreground">Step {step+1} of {STEP_KEYS.length}</span>
              <div className="flex gap-2">
                <Button variant="ghost" size="sm" onClick={() => setStep((s) => Math.max(0, s-1))} disabled={step === 0}>Back</Button>
                <Button variant="outline" size="sm" onClick={() => setStep((s) => Math.min(STEP_KEYS.length-1, s+1))}>Next</Button>
              </div>
            </CardFooter>
          </Card>
        </TabsContent>

         {/* Model Config Tab */}
        <TabsContent value="model">
          <Card>
            <CardHeader>
              <CardTitle>Model Configuration</CardTitle>
              <CardDescription>
                Choose the AI model and configure its parameters. Powered by LiteLLM with support for 100+ providers.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <LiteLLMModelSelector
                provider={provider}
                model={model}
                temperature={temperature}
                maxTokens={maxTokens}
                onProviderChange={setProvider}
                onModelChange={setModel}
                onTemperatureChange={setTemperature}
                onMaxTokensChange={setMaxTokens}
                showModelInfo={true}
              />
            </CardContent>
            <CardFooter className="flex justify-between items-center p-4">
              <span className="text-sm text-muted-foreground">Step {step+1} of {STEP_KEYS.length}</span>
              <div className="flex gap-2">
                <Button variant="ghost" size="sm" onClick={() => setStep((s) => Math.max(0, s-1))} disabled={step === 0}>Back</Button>
                <Button variant="outline" size="sm" onClick={() => setStep((s) => Math.min(STEP_KEYS.length-1, s+1))}>Next</Button>
              </div>
            </CardFooter>
          </Card>
        </TabsContent>

        {/* Tools Tab */}
        <TabsContent value="tools">
          <Card>
            <CardHeader>
              <CardTitle>Tools & MCP Servers</CardTitle>
              <CardDescription>
                Connect external tools and MCP servers to extend agent capabilities.
                Tools allow your agent to perform actions and retrieve data.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <MCPToolSelector
                selectedTools={tools}
                onToolsChange={setTools}
              />
            </CardContent>
            <CardFooter className="flex justify-between items-center p-4">
              <span className="text-sm text-muted-foreground">Step {step+1} of {STEP_KEYS.length}</span>
              <div className="flex gap-2">
                <Button variant="ghost" size="sm" onClick={() => setStep((s) => Math.max(0, s-1))} disabled={step === 0}>Back</Button>
                <Button variant="outline" size="sm" onClick={() => setStep((s) => Math.min(STEP_KEYS.length-1, s+1))}>Next</Button>
              </div>
            </CardFooter>
          </Card>
        </TabsContent>

        {/* Memory & Tool Controls Tab */}
        <TabsContent value="memory">
          <Card>
            <CardHeader>
              <CardTitle>Memory & Tool Controls</CardTitle>
              <CardDescription>
                Configure conversation memory and tool usage for this agent.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-4">
                <h4 className="font-semibold">Memory Settings</h4>
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label>Strategy</Label>
                    <Select value={memoryStrategy} onValueChange={(value) => setMemoryStrategy(value as 'window' | 'summary')}>
                      <SelectTrigger>
                        <SelectValue placeholder="Select strategy" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="window">Window</SelectItem>
                        <SelectItem value="summary">Summary</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>Window Size</Label>
                    <Input
                      value={memoryWindowSize}
                      onChange={(event) => setMemoryWindowSize(event.target.value)}
                      type="number"
                      min={1}
                    />
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <Switch checked={includeSystemPrompt} onCheckedChange={setIncludeSystemPrompt} />
                  <Label>Include system prompt in memory</Label>
                </div>
              </div>

              <div className="space-y-4">
                <h4 className="font-semibold">Tool Usage</h4>
                <div className="flex items-center gap-3">
                  <Switch checked={toolUseEnabled} onCheckedChange={setToolUseEnabled} />
                  <Label>Enable tools for this agent</Label>
                </div>
                <div className="space-y-2">
                  <Label>Allowed Tools</Label>
                  <div className="flex flex-wrap gap-2">
                    {tools.map((tool) => (
                      <Badge
                        key={tool.name}
                        variant={toolAllowlist.includes(tool.name) ? 'default' : 'outline'}
                        className="cursor-pointer"
                        onClick={() => {
                          if (toolAllowlist.includes(tool.name)) {
                            setToolAllowlist(toolAllowlist.filter((name) => name !== tool.name))
                          } else {
                            setToolAllowlist([...toolAllowlist, tool.name])
                          }
                        }}
                      >
                        {tool.name}
                      </Badge>
                    ))}
                    {tools.length === 0 && (
                      <p className="text-sm text-muted-foreground">No tools configured yet.</p>
                    )}
                  </div>
                </div>
              </div>
            </CardContent>
            <CardFooter className="flex justify-between items-center p-4">
              <span className="text-sm text-muted-foreground">Step {step+1} of {STEP_KEYS.length}</span>
              <div className="flex gap-2">
                <Button variant="ghost" size="sm" onClick={() => setStep((s) => Math.max(0, s-1))} disabled={step === 0}>Back</Button>
                <Button variant="outline" size="sm" onClick={() => setStep((s) => Math.min(STEP_KEYS.length-1, s+1))}>Next</Button>
              </div>
            </CardFooter>
          </Card>
        </TabsContent>

        {/* Variables Tab */}
        <TabsContent value="variables">
          <Card>
            <CardHeader>
              <CardTitle>Required Variables</CardTitle>
              <CardDescription>
                Specify which user variables are required for this agent
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-2">
                <Input
                  placeholder="Variable name (e.g., instagram_profile_id)"
                  value={newVar}
                  onChange={(e) => setNewVar(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault()
                      handleAddRequiredVar()
                    }
                  }}
                />
                <Button onClick={handleAddRequiredVar} type="button">
                  Add
                </Button>
              </div>

              <div className="space-y-2">
                {requiredVars.length === 0 ? (
                  <p className="text-sm text-muted-foreground">
                    No required variables
                  </p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {requiredVars.map((varName) => (
                      <Badge
                        key={varName}
                        variant="secondary"
                        className="cursor-pointer"
                        onClick={() => handleRemoveRequiredVar(varName)}
                      >
                        {varName} ×
                      </Badge>
                    ))}
                  </div>
                )}
              </div>

              <p className="text-xs text-muted-foreground">
                Click on a variable to remove it. Required variables must be set before users can chat with this agent.
              </p>
            </CardContent>
            <CardFooter className="flex justify-between items-center p-4">
              <span className="text-sm text-muted-foreground">Step {step+1} of {STEP_KEYS.length}</span>
              <div className="flex gap-2">
                <Button variant="ghost" size="sm" onClick={() => setStep((s) => Math.max(0, s-1))} disabled={step === 0}>Back</Button>
                <Button variant="outline" size="sm" onClick={() => setStep((s) => Math.min(STEP_KEYS.length-1, s+1))}>Next</Button>
              </div>
            </CardFooter>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
