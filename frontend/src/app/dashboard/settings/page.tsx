'use client'

/**
 * Settings Page
 *
 * Admin-only page for managing:
 * - AI Provider credentials (OpenAI, Anthropic, Ollama)
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Settings as SettingsIcon,
  Key,
  Eye,
  EyeOff,
  Loader2,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Server
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Switch } from '@/components/ui/switch'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { apiClient } from '@/lib/api'
import type { ProviderCredentials, ProviderCredentialsUpdate } from '@/types'

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="text-muted-foreground mt-2">
          Manage platform settings and AI provider credentials
        </p>
      </div>

      {/* Settings Tabs */}
      <Tabs defaultValue="providers" className="space-y-6">
        <TabsList>
          <TabsTrigger value="providers">
            <Key className="h-4 w-4 mr-2" />
            AI Providers
          </TabsTrigger>
        </TabsList>

        <TabsContent value="providers">
          <ProviderCredentialsSection />
        </TabsContent>
      </Tabs>
    </div>
  )
}

function ProviderCredentialsSection() {
  const queryClient = useQueryClient()
  const [showKeys, setShowKeys] = useState<Record<string, boolean>>({})
  const [workspaceId, setWorkspaceId] = useState('')

  // Form state for each provider
  const [openaiKey, setOpenaiKey] = useState('')
  const [openaiEnabled, setOpenaiEnabled] = useState(true)
  const [anthropicKey, setAnthropicKey] = useState('')
  const [anthropicEnabled, setAnthropicEnabled] = useState(true)
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434')
  const [ollamaEnabled, setOllamaEnabled] = useState(true)

  const { data: credentials, isLoading, error } = useQuery({
    queryKey: ['provider-credentials', workspaceId],
    queryFn: () => apiClient.getProviderCredentials(workspaceId || undefined),
    staleTime: 60000,
  })

  const updateMutation = useMutation({
    mutationFn: (data: ProviderCredentialsUpdate) =>
      apiClient.updateProviderCredentials(data, workspaceId || undefined),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['provider-credentials'] })
      queryClient.invalidateQueries({ queryKey: ['available-providers'] })
      // Clear local form state for API keys (we don't want to keep them)
      setOpenaiKey('')
      setAnthropicKey('')
    },
  })

  const toggleShowKey = (provider: string) => {
    setShowKeys((prev) => ({ ...prev, [provider]: !prev[provider] }))
  }

  const handleSaveOpenAI = () => {
    updateMutation.mutate({
      openai: {
        api_key: openaiKey || undefined,
        enabled: openaiEnabled,
      },
    })
  }

  const handleSaveAnthropic = () => {
    updateMutation.mutate({
      anthropic: {
        api_key: anthropicKey || undefined,
        enabled: anthropicEnabled,
      },
    })
  }

  const handleSaveOllama = () => {
    updateMutation.mutate({
      ollama: {
        base_url: ollamaUrl || undefined,
        enabled: ollamaEnabled,
      },
    })
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    )
  }

  if (error) {
    return (
      <Card>
        <CardContent className="py-8">
          <div className="flex items-center justify-center gap-2 text-destructive">
            <XCircle className="h-5 w-5" />
            <span>Failed to load provider settings. You may not have admin access.</span>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>AI Provider Credentials</CardTitle>
          <CardDescription>
            Configure API keys for AI model providers. These credentials are used when agents
            interact with external AI services.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex flex-col gap-3">
            <Label htmlFor="workspace-id">Workspace scope (optional)</Label>
            <Input
              id="workspace-id"
              value={workspaceId}
              onChange={(event) => setWorkspaceId(event.target.value)}
              placeholder="Workspace ID (leave empty for org defaults)"
            />
            <p className="text-xs text-muted-foreground">
              When set, these credentials override organization defaults for the specified workspace.
            </p>
          </div>
          {/* OpenAI */}
          <div className="border rounded-lg p-4 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-lg bg-green-100 dark:bg-green-900 flex items-center justify-center">
                  <span className="font-bold text-green-700 dark:text-green-300">AI</span>
                </div>
                <div>
                  <h3 className="font-semibold">OpenAI</h3>
                  <p className="text-sm text-muted-foreground">GPT-4, GPT-3.5, and more</p>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <ProviderStatus
                  configured={credentials?.openai?.configured}
                  enabled={credentials?.openai?.enabled}
                  fromEnv={credentials?.openai?.from_env}
                />
                <div className="flex items-center gap-2">
                  <Label htmlFor="openai-enabled" className="text-sm">Enabled</Label>
                  <Switch
                    id="openai-enabled"
                    checked={openaiEnabled}
                    onCheckedChange={setOpenaiEnabled}
                    disabled={!credentials?.openai?.configured}
                  />
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="openai-key">API Key</Label>
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Input
                    id="openai-key"
                    type={showKeys.openai ? 'text' : 'password'}
                    value={openaiKey}
                    onChange={(e) => setOpenaiKey(e.target.value)}
                    placeholder={credentials?.openai?.api_key || 'sk-...'}
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="absolute right-0 top-0 h-full px-3"
                    onClick={() => toggleShowKey('openai')}
                  >
                    {showKeys.openai ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </Button>
                </div>
                <Button
                  onClick={handleSaveOpenAI}
                  disabled={updateMutation.isPending}
                >
                  {updateMutation.isPending ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    'Save'
                  )}
                </Button>
              </div>
              <p className="text-xs text-muted-foreground">
                Get your API key from{' '}
                <a
                  href="https://platform.openai.com/api-keys"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary hover:underline"
                >
                  platform.openai.com
                </a>
              </p>
            </div>
          </div>

          {/* Anthropic */}
          <div className="border rounded-lg p-4 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-lg bg-orange-100 dark:bg-orange-900 flex items-center justify-center">
                  <span className="font-bold text-orange-700 dark:text-orange-300">A</span>
                </div>
                <div>
                  <h3 className="font-semibold">Anthropic</h3>
                  <p className="text-sm text-muted-foreground">Claude 3, Claude 3.5</p>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <ProviderStatus
                  configured={credentials?.anthropic?.configured}
                  enabled={credentials?.anthropic?.enabled}
                  fromEnv={credentials?.anthropic?.from_env}
                />
                <div className="flex items-center gap-2">
                  <Label htmlFor="anthropic-enabled" className="text-sm">Enabled</Label>
                  <Switch
                    id="anthropic-enabled"
                    checked={anthropicEnabled}
                    onCheckedChange={setAnthropicEnabled}
                    disabled={!credentials?.anthropic?.configured}
                  />
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="anthropic-key">API Key</Label>
              <div className="flex gap-2">
                <div className="relative flex-1">
                  <Input
                    id="anthropic-key"
                    type={showKeys.anthropic ? 'text' : 'password'}
                    value={anthropicKey}
                    onChange={(e) => setAnthropicKey(e.target.value)}
                    placeholder={credentials?.anthropic?.api_key || 'sk-ant-...'}
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="absolute right-0 top-0 h-full px-3"
                    onClick={() => toggleShowKey('anthropic')}
                  >
                    {showKeys.anthropic ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </Button>
                </div>
                <Button
                  onClick={handleSaveAnthropic}
                  disabled={updateMutation.isPending}
                >
                  {updateMutation.isPending ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    'Save'
                  )}
                </Button>
              </div>
              <p className="text-xs text-muted-foreground">
                Get your API key from{' '}
                <a
                  href="https://console.anthropic.com/settings/keys"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary hover:underline"
                >
                  console.anthropic.com
                </a>
              </p>
            </div>
          </div>

          {/* Ollama */}
          <div className="border rounded-lg p-4 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="h-10 w-10 rounded-lg bg-purple-100 dark:bg-purple-900 flex items-center justify-center">
                  <Server className="h-5 w-5 text-purple-700 dark:text-purple-300" />
                </div>
                <div>
                  <h3 className="font-semibold">Ollama (Local)</h3>
                  <p className="text-sm text-muted-foreground">Llama, Mistral, and more</p>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <ProviderStatus
                  configured={credentials?.ollama?.configured}
                  enabled={credentials?.ollama?.enabled}
                  fromEnv={credentials?.ollama?.from_env}
                />
                <div className="flex items-center gap-2">
                  <Label htmlFor="ollama-enabled" className="text-sm">Enabled</Label>
                  <Switch
                    id="ollama-enabled"
                    checked={ollamaEnabled}
                    onCheckedChange={setOllamaEnabled}
                  />
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="ollama-url">Server URL</Label>
              <div className="flex gap-2">
                <Input
                  id="ollama-url"
                  type="text"
                  value={ollamaUrl}
                  onChange={(e) => setOllamaUrl(e.target.value)}
                  placeholder={credentials?.ollama?.base_url || 'http://localhost:11434'}
                />
                <Button
                  onClick={handleSaveOllama}
                  disabled={updateMutation.isPending}
                >
                  {updateMutation.isPending ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    'Save'
                  )}
                </Button>
              </div>
              <p className="text-xs text-muted-foreground">
                Install Ollama from{' '}
                <a
                  href="https://ollama.ai"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary hover:underline"
                >
                  ollama.ai
                </a>
                {' '}and run it locally
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Info Card */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <AlertCircle className="h-5 w-5" />
            Security Note
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            API keys are encrypted and stored securely. They are never exposed in API responses
            (only masked versions are shown). If you have credentials configured via environment
            variables, they will be used as defaults.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}

function ProviderStatus({
  configured,
  enabled,
  fromEnv,
}: {
  configured?: boolean
  enabled?: boolean
  fromEnv?: boolean
}) {
  if (!configured) {
    return (
      <Badge variant="secondary" className="gap-1">
        <XCircle className="h-3 w-3" />
        Not Configured
      </Badge>
    )
  }

  if (!enabled) {
    return (
      <Badge variant="outline" className="gap-1">
        <XCircle className="h-3 w-3" />
        Disabled
      </Badge>
    )
  }

  return (
    <div className="flex items-center gap-2">
      <Badge variant="default" className="gap-1 bg-green-600">
        <CheckCircle2 className="h-3 w-3" />
        Active
      </Badge>
      {fromEnv && (
        <Badge variant="outline" className="text-xs">
          From ENV
        </Badge>
      )}
    </div>
  )
}
