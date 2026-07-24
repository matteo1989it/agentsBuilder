'use client'

import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Loader2, CheckCircle2, XCircle, Wrench, Zap } from 'lucide-react'
import { apiClient } from '@/lib/api'
import { cn } from '@/lib/utils'

interface LiteLLMModelSelectorProps {
  provider: string
  model: string
  temperature: string
  maxTokens: string
  onProviderChange: (provider: string) => void
  onModelChange: (model: string) => void
  onTemperatureChange: (temp: string) => void
  onMaxTokensChange: (tokens: string) => void
  showModelInfo?: boolean
  className?: string
}

export function LiteLLMModelSelector({
  provider,
  model,
  temperature,
  maxTokens,
  onProviderChange,
  onModelChange,
  onTemperatureChange,
  onMaxTokensChange,
  showModelInfo = true,
  className,
}: LiteLLMModelSelectorProps) {
  const [customModel, setCustomModel] = useState('')
  const [useCustomModel, setUseCustomModel] = useState(false)

  // Fetch available providers
  const { data: providersData, isLoading: providersLoading } = useQuery({
    queryKey: ['litellm-providers'],
    queryFn: () => apiClient.getLiteLLMProviders(),
    staleTime: 5 * 60 * 1000, // 5 minutes
  })

  // Fetch models for selected provider
  const { data: modelsData, isLoading: modelsLoading } = useQuery({
    queryKey: ['litellm-models', provider],
    queryFn: () => apiClient.getLiteLLMModels(provider),
    enabled: !!provider,
    staleTime: 5 * 60 * 1000,
  })

  // Fetch model info when model is selected
  const { data: modelInfo, isLoading: modelInfoLoading } = useQuery({
    queryKey: ['litellm-model-info', provider, model],
    queryFn: () => apiClient.getLiteLLMModelInfo(provider, model),
    enabled: !!provider && !!model && showModelInfo,
    staleTime: 10 * 60 * 1000,
  })

  // Get available models - prioritize common models, then add from API
  const availableModels = modelsData?.common?.length
    ? [...new Set([...modelsData.common, ...(modelsData.models || [])])]
    : modelsData?.models || []

  // Handle provider change
  const handleProviderChange = (newProvider: string) => {
    onProviderChange(newProvider)
    // Reset model when provider changes
    setUseCustomModel(false)
    setCustomModel('')
    // Set default model for the new provider
    const defaultModels: Record<string, string> = {
      openai: 'gpt-4-turbo',
      anthropic: 'claude-3-5-sonnet-20241022',
      ollama: 'llama2',
      groq: 'llama-3.1-70b-versatile',
    }
    onModelChange(defaultModels[newProvider] || '')
  }

  // Handle model selection
  const handleModelChange = (value: string) => {
    if (value === '__custom__') {
      setUseCustomModel(true)
    } else {
      setUseCustomModel(false)
      onModelChange(value)
    }
  }

  // Handle custom model input
  const handleCustomModelBlur = () => {
    if (customModel.trim()) {
      onModelChange(customModel.trim())
    }
  }

  // Check if current model is in the list
  useEffect(() => {
    if (model && availableModels.length > 0 && !availableModels.includes(model)) {
      setUseCustomModel(true)
      setCustomModel(model)
    }
  }, [model, availableModels])

  const configuredProviders = providersData?.configured || []

  return (
    <div className={cn('space-y-4', className)}>
      <div className="grid gap-4 md:grid-cols-2">
        {/* Provider Selection */}
        <div className="space-y-2">
          <Label htmlFor="provider">Model Provider</Label>
          <Select
            value={provider}
            onValueChange={handleProviderChange}
            disabled={providersLoading}
          >
            <SelectTrigger>
              {providersLoading ? (
                <span className="flex items-center gap-2">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Loading...
                </span>
              ) : (
                <SelectValue placeholder="Select provider" />
              )}
            </SelectTrigger>
            <SelectContent>
              {providersData?.providers?.map((p) => (
                <SelectItem key={p.name} value={p.name}>
                  <span className="flex items-center gap-2">
                    {p.name.charAt(0).toUpperCase() + p.name.slice(1)}
                    {p.configured ? (
                      <CheckCircle2 className="h-3 w-3 text-green-500" />
                    ) : (
                      <XCircle className="h-3 w-3 text-muted-foreground" />
                    )}
                  </span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <p className="text-xs text-muted-foreground">
            {configuredProviders.length > 0 ? (
              <>Configured: {configuredProviders.join(', ')}</>
            ) : (
              'No providers configured yet'
            )}
          </p>
        </div>

        {/* Model Selection */}
        <div className="space-y-2">
          <Label htmlFor="model">Model</Label>
          {useCustomModel ? (
            <div className="flex gap-2">
              <Input
                placeholder="Enter custom model name"
                value={customModel}
                onChange={(e) => setCustomModel(e.target.value)}
                onBlur={handleCustomModelBlur}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    handleCustomModelBlur()
                  }
                }}
              />
              <button
                type="button"
                className="text-xs text-muted-foreground hover:text-foreground"
                onClick={() => {
                  setUseCustomModel(false)
                  if (availableModels.length > 0) {
                    onModelChange(availableModels[0])
                  }
                }}
              >
                Cancel
              </button>
            </div>
          ) : (
            <Select
              value={model}
              onValueChange={handleModelChange}
              disabled={modelsLoading || !provider}
            >
              <SelectTrigger>
                {modelsLoading ? (
                  <span className="flex items-center gap-2">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Loading...
                  </span>
                ) : (
                  <SelectValue placeholder="Select model" />
                )}
              </SelectTrigger>
              <SelectContent>
                {/* Common models first */}
                {modelsData?.common?.map((m) => (
                  <SelectItem key={m} value={m}>
                    <span className="flex items-center gap-2">
                      {m}
                      <Badge variant="secondary" className="text-[10px] px-1 py-0">
                        Popular
                      </Badge>
                    </span>
                  </SelectItem>
                ))}

                {/* Divider if there are common models */}
                {modelsData?.common?.length && modelsData?.models?.length ? (
                  <SelectItem value="__divider__" disabled>
                    <span className="text-xs text-muted-foreground">
                      ─── Other Models ───
                    </span>
                  </SelectItem>
                ) : null}

                {/* Other models */}
                {modelsData?.models
                  ?.filter((m) => !modelsData.common?.includes(m))
                  .slice(0, 20)
                  .map((m) => (
                    <SelectItem key={m} value={m}>
                      {m}
                    </SelectItem>
                  ))}

                {/* Custom option */}
                <SelectItem value="__custom__">
                  <span className="text-muted-foreground">+ Enter custom model</span>
                </SelectItem>
              </SelectContent>
            </Select>
          )}
          <p className="text-xs text-muted-foreground">
            {modelsData?.total ? `${modelsData.total} models available` : 'Select a provider first'}
          </p>
        </div>
      </div>

      {/* Model Info Badges */}
      {showModelInfo && modelInfo && (
        <div className="flex flex-wrap gap-2">
          {modelInfo.supports_tools && (
            <Badge variant="outline" className="text-xs">
              <Wrench className="h-3 w-3 mr-1" />
              Tool Support
            </Badge>
          )}
          {modelInfo.supports_parallel_tools && (
            <Badge variant="outline" className="text-xs">
              <Zap className="h-3 w-3 mr-1" />
              Parallel Tools
            </Badge>
          )}
          {modelInfo.supports_streaming && (
            <Badge variant="outline" className="text-xs">
              Streaming
            </Badge>
          )}
          {modelInfo.max_tokens && (
            <Badge variant="secondary" className="text-xs">
              Max: {modelInfo.max_tokens.toLocaleString()} tokens
            </Badge>
          )}
        </div>
      )}

      {/* Temperature and Max Tokens */}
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
            onChange={(e) => onTemperatureChange(e.target.value)}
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
            onChange={(e) => onMaxTokensChange(e.target.value)}
          />
          <p className="text-xs text-muted-foreground">
            Maximum response length
          </p>
        </div>
      </div>
    </div>
  )
}
