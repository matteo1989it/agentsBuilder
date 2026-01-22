'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { ArrowLeft, Save, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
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
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import { apiClient } from '@/lib/api'
import type { CreateAgentRequest, ModelConfig, ToolConfig, MemoryConfig, ToolUseConfig } from '@/types'

export default function NewAgentPage() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [agentId] = useState<string | undefined>(undefined)
  // Wizard steps: mapping of step keys to UI sections
  const STEP_KEYS = ['basic','prompt','model','tools','memory','variables'] as const
  const [step, setStep] = useState<number>(0)

  // Form state
  const [name, setName] = useState('')
  const [type, setType] = useState<'single' | 'workflow'>('single')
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
  const [provider, setProvider] = useState<'openai' | 'anthropic' | 'ollama'>('openai')
  const [model, setModel] = useState('gpt-4-turbo-preview')
  const [temperature, setTemperature] = useState('0.7')
  const [maxTokens, setMaxTokens] = useState('')

  // Fetch models based on provider
  const { data: providerModels = [], isLoading: modelsLoading } = useQuery({
    queryKey: ['provider-models', provider],
    queryFn: () => apiClient.getProviderModels(provider),
    enabled: !!provider,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })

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

  const modelOptions: Record<string, string[]> = {
    openai: providerModels.map((m: any) => m.model || m.id),
    anthropic: providerModels.map((m: any) => m.model || m.id),
    ollama: providerModels.map((m: any) => m.model || m.id),
  }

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
          <TabsTrigger value="basic">Basic Info</TabsTrigger>
          <TabsTrigger value="prompt">System Prompt</TabsTrigger>
          <TabsTrigger value="model">Model Config</TabsTrigger>
          <TabsTrigger value="tools">Tools</TabsTrigger>
          <TabsTrigger value="memory">Memory & Tool Controls</TabsTrigger>
          <TabsTrigger value="variables">Variables</TabsTrigger>
        </TabsList>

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
                  <Select value={type} onValueChange={(v) => setType(v as 'single' | 'workflow')}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="single">Single Agent</SelectItem>
                      <SelectItem value="workflow">Multi-Agent Workflow</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <p className="text-xs text-muted-foreground">
                  Single agents work independently. Workflows orchestrate multiple agents.
                </p>
              </div>

              {type === 'workflow' && (
                <div className="p-4 border rounded-lg bg-muted/50">
                  <p className="text-sm text-muted-foreground">
                    Multi-agent workflows are not yet implemented in this UI.
                    Please create a single agent for now.
                  </p>
                </div>
              )}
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

         {/* Model Config Tab */}
        <TabsContent value="model">
          <Card>
            <CardHeader>
              <CardTitle>Model Configuration</CardTitle>
              <CardDescription>
                Choose the AI model and configure its parameters
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="provider">Model Provider</Label>
                  <div className="relative">
                    <Select
                      value={provider}
                       onValueChange={(v) => {
                         setProvider(v as 'openai' | 'anthropic' | 'ollama')
                         setModel('') // Reset model when provider changes
                       }}
                    >
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="openai">OpenAI</SelectItem>
                        <SelectItem value="anthropic">Anthropic</SelectItem>
                        <SelectItem value="ollama">Ollama (Local)</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="model">Model</Label>
                  <div className="relative">
                    <Select value={model} onValueChange={setModel}>
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                       <SelectContent>
                         {providerModels.length > 0 ? (
                           providerModels.map((m: any) => (
                             <SelectItem key={m.id || m.model} value={m.id || m.model}>
                               <div className="flex items-center gap-2">
                                 <span className="font-medium">{m.name || m.model}</span>
                                 {m.description && (
                                   <span className="text-xs text-muted-foreground truncate">
                                     {m.description}
                                   </span>
                                 )}
                               </div>
                             </SelectItem>
                           ))
                         ) : modelsLoading ? (
                           <SelectItem disabled>
                             <div className="flex items-center gap-2">
                               <Loader2 className="h-4 w-4 animate-spin" />
                               <span>Loading models...</span>
                             </div>
                           </SelectItem>
                         ) : (
                           <SelectItem disabled>
                             No models available
                           </SelectItem>
                         )}
                       </SelectContent>
                    </Select>
                  </div>
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label htmlFor="temperature">Temperature</Label>
                  <Input
                    id="temperature"
                    type="number"
                    min="0"
                    max="2"
                    step="0.1"
                    value={temperature}
                    onChange={(e) => setTemperature(e.target.value)}
                  />
                  <p className="text-xs text-muted-foreground">
                    Higher = more creative (0-2). Default: 0.7
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="maxTokens">Max Tokens (Optional)</Label>
                  <Input
                    id="maxTokens"
                    type="number"
                    placeholder="Leave empty for default"
                    value={maxTokens}
                    onChange={(e) => setMaxTokens(e.target.value)}
                  />
                  <p className="text-xs text-muted-foreground">
                    Maximum response length
                  </p>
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
