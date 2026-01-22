'use client'

import { useState, useEffect } from 'react'
import { useRouter, useParams } from 'next/navigation'
import { ArrowLeft, Save, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { PromptEditor } from '@/components/editor/prompt-editor'
import { MCPToolSelector } from '@/components/agent/mcp-tool-selector'
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import { apiClient } from '@/lib/api'
import type { UpdateAgentRequest, ModelConfig, ToolConfig } from '@/types'

export default function EditAgentPage() {
  const router = useRouter()
  const params = useParams()
  const agentId = params.id as string
  const queryClient = useQueryClient()
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Form state
  const [name, setName] = useState('')
  const [type, setType] = useState<'single' | 'workflow'>('single')
  const [systemPrompt, setSystemPrompt] = useState('')

  // Model configuration
  const [provider, setProvider] = useState<'openai' | 'anthropic' | 'ollama'>('openai')
  const [model, setModel] = useState('gpt-4-turbo-preview')
  const [temperature, setTemperature] = useState('0.7')
  const [maxTokens, setMaxTokens] = useState('')

  // Tools and variables
  const [tools, setTools] = useState<ToolConfig[]>([])
  const [toolUseEnabled, setToolUseEnabled] = useState(true)
  const [toolAllowlist, setToolAllowlist] = useState<string[]>([])
  const [requiredVars, setRequiredVars] = useState<string[]>([])
  const [optionalVars, setOptionalVars] = useState<string[]>([])
  const [newVar, setNewVar] = useState('')

  // Memory settings
  const [memoryStrategy, setMemoryStrategy] = useState<'window' | 'summary'>('window')
  const [memoryWindowSize, setMemoryWindowSize] = useState('10')
  const [includeSystemPrompt, setIncludeSystemPrompt] = useState(true)

  // RAG settings
  const [ragEnabled, setRagEnabled] = useState(false)

  // Fetch agent data
  const { data: agent, isLoading: isLoadingAgent, error: fetchError } = useQuery({
    queryKey: ['agent', agentId],
    queryFn: () => apiClient.getAgent(agentId),
    enabled: !!agentId,
  })

  // Populate form when agent data is loaded
  useEffect(() => {
    if (agent) {
      setName(agent.name)
      setType(agent.type)
      setSystemPrompt(agent.system_prompt_template)
      setProvider(agent.model_config.provider)
      setModel(agent.model_config.model)
      setTemperature(String(agent.model_config.temperature))
      setMaxTokens(agent.model_config.max_tokens ? String(agent.model_config.max_tokens) : '')
      setTools(agent.tools || [])
      setToolUseEnabled(agent.tool_use_config?.enabled ?? true)
      setToolAllowlist(agent.tool_use_config?.allowlist || [])
      setMemoryStrategy(agent.memory_config?.strategy || 'window')
      setMemoryWindowSize(String(agent.memory_config?.window_size || 10))
      setIncludeSystemPrompt(agent.memory_config?.include_system ?? true)
      setRequiredVars(agent.required_user_variables || [])
      setOptionalVars(agent.optional_user_variables || [])
      setRagEnabled(agent.rag_enabled)
    }
  }, [agent])

  const modelOptions = {
    openai: [
      'gpt-4-turbo-preview',
      'gpt-4',
      'gpt-3.5-turbo',
    ],
    anthropic: [
      'claude-3-5-sonnet-20241022',
      'claude-3-opus-20240229',
      'claude-3-sonnet-20240229',
      'claude-3-haiku-20240307',
    ],
    ollama: [
      'llama2',
      'mistral',
      'codellama',
    ],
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

  // Update agent mutation
  const updateAgentMutation = useMutation({
    mutationFn: (data: UpdateAgentRequest) => apiClient.updateAgent(agentId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
      queryClient.invalidateQueries({ queryKey: ['agent', agentId] })
      router.push('/dashboard/agents')
    },
    onError: (err: any) => {
      setError(err.message || 'Failed to update agent')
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

      const agentData: UpdateAgentRequest = {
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

      await updateAgentMutation.mutateAsync(agentData)
    } catch (error) {
      console.error('Failed to update agent:', error)
    }
  }

  if (isLoadingAgent) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin mx-auto text-primary" />
          <p className="text-muted-foreground">Loading agent...</p>
        </div>
      </div>
    )
  }

  if (fetchError || !agent) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Card>
          <CardContent className="p-6">
            <p className="text-destructive">
              {fetchError ? 'Failed to load agent. Please try again.' : 'Agent not found.'}
            </p>
            <Link href="/dashboard/agents" className="mt-4 inline-block">
              <Button variant="outline">Back to Agents</Button>
            </Link>
          </CardContent>
        </Card>
      </div>
    )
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
            <h1 className="text-3xl font-bold">Edit Agent</h1>
            <p className="text-muted-foreground mt-1">
              Modify your AI agent configuration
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
              Save Changes
            </>
          )}
        </Button>
      </div>

      {/* Error message */}
      {error && (
        <Card className="border-destructive">
          <CardContent className="p-4">
            <p className="text-sm text-destructive">{error}</p>
          </CardContent>
        </Card>
      )}

      <Tabs defaultValue="basic" className="space-y-4">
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
                    Please use a single agent for now.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* System Prompt Tab */}
        <TabsContent value="prompt">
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
                height="500px"
              />
              <div className="mt-4 p-4 border rounded-lg bg-muted/50">
                <p className="text-sm font-medium mb-2">Available Variables:</p>
                <div className="flex flex-wrap gap-2">
                  <Badge variant="outline">{'{{system.current_date}}'}</Badge>
                  <Badge variant="outline">{'{{system.current_time}}'}</Badge>
                  <Badge variant="outline">{'{{user.name}}'}</Badge>
                  <Badge variant="outline">{'{{user.email}}'}</Badge>
                  <Badge variant="outline">{'{{organization.company_name}}'}</Badge>
                  <Badge variant="outline">{'{{agent.agent_specialty}}'}</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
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
                        setModel(modelOptions[v as keyof typeof modelOptions][0])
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
                        {modelOptions[provider].map((m) => (
                          <SelectItem key={m} value={m}>
                            {m}
                          </SelectItem>
                        ))}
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
                        {varName} x
                      </Badge>
                    ))}
                  </div>
                )}
              </div>

              <p className="text-xs text-muted-foreground">
                Click on a variable to remove it. Required variables must be set before users can chat with this agent.
              </p>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
