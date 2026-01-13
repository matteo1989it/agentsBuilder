'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { ArrowLeft, Save, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { PromptEditor } from '@/components/editor/prompt-editor'
import { Badge } from '@/components/ui/badge'
import { apiClient } from '@/lib/api'
import type { CreateAgentRequest, ModelConfig, ToolConfig } from '@/types'

export default function NewAgentPage() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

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

  // Tools and variables
  const [tools, setTools] = useState<ToolConfig[]>([])
  const [requiredVars, setRequiredVars] = useState<string[]>(['name'])
  const [optionalVars, setOptionalVars] = useState<string[]>([])
  const [newVar, setNewVar] = useState('')

  // RAG settings
  const [ragEnabled, setRagEnabled] = useState(false)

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
                Connect external tools and MCP servers to extend agent capabilities
              </CardDescription>
            </CardHeader>
            <CardContent>
              {tools.length === 0 ? (
                <div className="text-center py-12">
                  <p className="text-muted-foreground mb-4">
                    No tools configured yet
                  </p>
                  <p className="text-sm text-muted-foreground">
                    Tools configuration UI coming soon. For now, agents can be created without tools.
                  </p>
                </div>
              ) : (
                <div className="space-y-2">
                  {tools.map((tool, index) => (
                    <div key={index} className="p-4 border rounded-lg">
                      <p className="font-medium">{tool.name}</p>
                      <p className="text-sm text-muted-foreground">{tool.type}</p>
                    </div>
                  ))}
                </div>
              )}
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
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
