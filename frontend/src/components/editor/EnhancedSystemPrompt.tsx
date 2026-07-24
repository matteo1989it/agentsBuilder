'use client'

import { useState, useEffect } from 'react'
import { ChevronDown, ChevronRight, Search, RefreshCw, X, Plus, Code, Info, BookOpen, Zap, AlertTriangle } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { PromptEditor } from '@/components/editor/prompt-editor'
import { apiClient } from '@/lib/api'
import type { Variables, VariableSchema } from '@/types'
import { cn } from '@/lib/utils'

interface EnhancedSystemPromptProps {
  systemPrompt: string
  onChange: (prompt: string) => void
  agentId?: string
}

interface VariableValue {
  key: string
  value: any
  schema?: VariableSchema
  computed?: string
  scope: 'system' | 'organization' | 'agent' | 'user' | 'session' | 'context'
}

const DEFAULT_SYSTEM_VARS = {
  'system.current_date': 'Current Date',
  'system.current_time': 'Current Time',
  'system.timestamp': 'Timestamp',
  'system.agent_id': 'Agent ID',
  'system.workspace_id': 'Workspace ID',
}

const AVAILABLE_VARIABLES: Record<string, string[]> = {
  system: Object.keys(DEFAULT_SYSTEM_VARS),
  organization: [],
  agent: [],
  user: [],
  session: [],
  context: [],
}

export function EnhancedSystemPrompt({ systemPrompt, onChange, agentId }: EnhancedSystemPromptProps) {
  const [isExpanded, setIsExpanded] = useState<Record<string, boolean>>({
    system: true,
    organization: false,
    agent: false,
    user: false,
    session: false,
    context: false,
  })
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedScope, setSelectedScope] = useState<string>('all')
  const [availableVars, setAvailableVars] = useState<Record<string, VariableValue[]>>({})
  const [selectedVars, setSelectedVars] = useState<Record<string, string[]>>({})
  const [computedPreview, setComputedPreview] = useState<string>('')
  const [validationIssues, setValidationIssues] = useState<string[]>([])
  const [showQuickInsert, setShowQuickInsert] = useState(false)

  // Mock user/organization data for preview (would come from auth context)
  const mockUserData = {
    system: {
      current_date: new Date().toISOString().split('T')[0],
      current_time: new Date().toTimeString(),
      timestamp: Date.now().toString(),
      agent_id: agentId || 'N/A',
      workspace_id: 'ws-default',
    },
    organization: {
      company_name: 'Acme Corporation',
      team_name: 'Marketing Team',
    },
    user: {
      name: 'Current User',
      email: 'user@example.com',
    },
    agent: agentId ? {
      agent_specialty: 'Content Generator',
      agent_id: agentId,
    } : {},
  }

  // Compute values for selected variables
  useEffect(() => {
    const vars = selectedVars
    const computed: Record<string, string> = {}

    Object.entries(vars).forEach(([scope, keys]) => {
      keys.forEach(key => {
        computed[`${scope}.${key}`] = computeVariableValue(scope, key)
      })
    })

    const preview = systemPrompt
    Object.entries(computed).forEach(([fullKey, value]) => {
      const variablePattern = `\\{\\{\\s*?${fullKey}\\}\\s*\\}\\}`
      const regex = new RegExp(variablePattern, 'g')
      preview = preview.replace(regex, (match) => {
        const computed = computed[fullKey]
        return computed !== '{{undefined}}' ? computed : match
      })
    })

    setComputedPreview(preview)
  }, [systemPrompt, selectedVars])

  const computeVariableValue = (scope: string, key: string): string => {
    switch (key) {
      case 'system.current_date':
        return mockUserData.system.current_date
      case 'system.current_time':
        return mockUserData.system.current_time
      case 'system.timestamp':
        return mockUserData.system.timestamp
      case 'system.agent_id':
        return mockUserData.system.agent_id
      case 'system.workspace_id':
        return mockUserData.system.workspace_id
      default:
        return availableVars[scope]?.find(v => v.key === key)?.value?.toString() || ''
    }
  }

  const validateSystemPrompt = (): string[] => {
    const issues: string[] = []
    const requiredVars = ['{{agent.agent_specialty}}', '{{agent.agent_id}}']

    requiredVars.forEach(varPattern => {
      const regex = new RegExp(varPattern.replace('{{', '\\{\\s*?').replace('}}', '\\s*\\}'), 'g')
      if (regex.test(systemPrompt)) {
        // Variable is used
        return
      }
      if (!regex.test(systemPrompt)) {
        issues.push(`Required variable ${varPattern} is not used`)
      }
    })

    // Check for undefined variable patterns
    const undefinedPattern = /\{\{[^}]+\}/g
    const matches = systemPrompt.match(undefinedPattern)
    if (matches) {
      matches.forEach(match => {
        const varName = match.replace(/[{}]/g, '')
        issues.push(`Undefined variable: ${varName}`)
      })
    }

    return issues
  }

  const handleRefresh = () => {
    setSearchQuery('')
    setSelectedVars({})
  }

  const toggleExpand = (scope: string) => {
    setIsExpanded(prev => ({ ...prev, [scope]: !prev[scope] }))
  }

  const toggleVarSelection = (scope: string, key: string) => {
    setSelectedVars(prev => {
      const scopeSelection = prev[scope] || []
      if (scopeSelection.includes(key)) {
        return { ...prev, [scope]: scopeSelection.filter(k => k !== key) }
      } else {
        return { ...prev, [scope]: [...scopeSelection, key] }
      }
    })
  }

  const insertVariable = (scope: string, position: number) => {
    const vars = selectedVars[scope] || []
    if (vars.length === 0) {
      return
    }
    
    const key = vars[0]
    const template = `{{${key}}}}`
    const cursorPosition = position * template.length
    const currentValue = systemPrompt
    const newValue = currentValue.slice(0, cursorPosition) + template + currentValue.slice(cursorPosition)
    onChange(newValue)
    
    setTimeout(() => {
      const textarea = document.querySelector('textarea')
      if (textarea) {
        textarea.focus()
        textarea.setSelectionRange(cursorPosition + template.length, cursorPosition + template.length)
      }
    }, 10)
  }

  const filteredScopes = Object.entries(availableVars).filter(([scope]) => {
    const hasVars = Object.keys(availableVars[scope] || {}).length > 0
    return selectedScope === 'all' || (selectedScope === scope && hasVars) || !Object.values(availableVars).some(([s]) => s !== scope && Object.keys(availableVars[s] || {}).length > 0)
  })

  const filteredVars = Object.entries(availableVars).filter(([scope, vars]) => {
    const searchLower = searchQuery.toLowerCase()
    if (selectedScope !== 'all' && selectedScope !== scope) return false
    return vars.some(v => 
      v.key.toLowerCase().includes(searchLower) ||
      (typeof v.value === 'string' && v.value.toLowerCase().includes(searchLower))
    )
  })

  const allSelectedCount = Object.values(selectedVars).flat().length

  const scopeColors: Record<string, string> = {
    system: 'bg-purple-50 border-purple-200',
    organization: 'bg-blue-50 border-blue-200',
    agent: 'bg-green-50 border-green-200',
    user: 'bg-orange-50 border-orange-200',
    session: 'bg-yellow-50 border-yellow-200',
    context: 'bg-pink-50 border-pink-200',
  }

  const scopeIcons: Record<string, React.ReactNode> = {
    system: <Zap className="h-4 w-4 text-purple-600" />,
    organization: <BookOpen className="h-4 w-4 text-blue-600" />,
    agent: <Info className="h-4 w-4 text-green-600" />,
    user: <AlertTriangle className="h-4 w-4 text-orange-600" />,
    session: <AlertTriangle className="h-4 w-4 text-yellow-600" />,
    context: <AlertTriangle className="h-4 w-4 text-pink-600" />,
  }

  // Validate whenever system prompt changes
  useEffect(() => {
    const issues = validateSystemPrompt()
    setValidationIssues(issues)
  }, [systemPrompt])

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-semibold">System Prompt & Variables</h3>
        <Button
          variant="ghost"
          size="sm"
          onClick={handleRefresh}
        >
          <RefreshCw className="h-4 w-4 mr-2" />
          Refresh
        </Button>
      </div>

      {/* Search */}
      <div className="relative mb-4">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <Input
          placeholder="Search variables..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="prompt-editor-input pl-10"
        />
      </div>

      {/* Scope Filter */}
      <div className="flex gap-2 mb-4">
        <Select value={selectedScope} onValueChange={setSelectedScope}>
          <SelectTrigger className="w-[200px]">
            <SelectValue placeholder="All Scopes" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Scopes</SelectItem>
            <SelectItem value="system">System</SelectItem>
            <SelectItem value="organization">Organization</SelectItem>
            <SelectItem value="agent">Agent</SelectItem>
            <SelectItem value="user">User</SelectItem>
            <SelectItem value="session">Session</SelectItem>
            <SelectItem value="context">Context</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Validation Issues */}
      {validationIssues.length > 0 && (
        <Card className="border-yellow-200 bg-yellow-50 p-4 mb-4">
          <CardContent className="flex items-start gap-3">
            <AlertTriangle className="h-5 w-5 text-yellow-600 flex-shrink-0 mt-0.5" />
            <div>
              <div className="font-medium text-sm text-yellow-800">Validation Warnings</div>
              <ul className="text-xs text-yellow-700 mt-2 space-y-1">
                {validationIssues.map((issue, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <span>•</span>
                    <span>{issue}</span>
                  </li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Variable Scopes */}
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="lg:col-span-1">
          <div className="space-y-4">
            {filteredScopes.map(([scope, vars]) => {
              const scopeCount = Object.keys(availableVars[scope] || {}).length
              const isExpanded = isExpanded[scope]
              const selectedScopeVars = selectedVars[scope] || []

              return (
                <Card key={scope} className={cn('transition-all duration-200', scopeColors[scope])}>
                  <div className="flex items-center justify-between p-4 cursor-pointer" onClick={() => toggleExpand(scope)}>
                    <div className="flex items-center gap-2">
                      {scopeIcons[scope]}
                      <span className="font-semibold">{scope}</span>
                      <Badge variant="secondary" className="ml-2">
                        {scopeCount} variables
                      </Badge>
                      {isExpanded ? (
                        <ChevronDown className="h-4 w-4 text-muted-foreground" />
                      ) : (
                        <ChevronRight className="h-4 w-4 text-muted-foreground" />
                      )}
                    </div>
                  </div>
                </div>

                {isExpanded && (
                  <CardContent className="pt-0 border-t-0">
                    {vars.length === 0 ? (
                      <p className="text-sm text-muted-foreground text-center py-4">
                        No variables in this scope
                      </p>
                    ) : (
                      <div className="space-y-2">
                        {vars.map((variable: VariableValue) => {
                          const isSelected = selectedScopeVars.includes(variable.key)
                          const computedValue = computeVariableValue(scope, variable.key)
                          const hasValue = variable.value !== undefined

                          return (
                            <div
                              key={variable.key}
                              className={cn(
                                'flex items-center gap-3 p-2 rounded-lg border-2 hover:bg-accent transition-all cursor-pointer',
                                isSelected && 'bg-primary/10 border-primary/50'
                              )}
                              onClick={() => toggleVarSelection(scope, variable.key)}
                            >
                              <div
                                className={cn(
                                  'w-5 h-5 rounded border-2 flex items-center justify-center',
                                  hasValue ? 'bg-green-100 border-green-300' : 'bg-gray-100 border-gray-300'
                                )}
                              >
                                {isSelected && (
                                  <div className="w-3 h-3">
                                    <div className="w-full h-full rounded-full bg-primary"></div>
                                  </div>
                                )}
                                <Info className="h-3 w-3 text-muted-foreground" />
                              </div>
                              <div className="flex-1 min-w-0">
                                <div className="font-medium text-sm">{variable.key}</div>
                                <div className="flex items-center gap-2">
                                  <span className="text-xs text-muted-foreground">
                                    {computedValue}
                                  </span>
                                  {variable.schema?.required && (
                                    <span className="text-destructive">*</span>
                                  )}
                                </div>
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    )}
                  </CardContent>
                )}
              </Card>
            )
            })}
          </div>
        </div>

        {/* Editor & Preview Panel */}
        <div className="lg:col-span-1">
          <Card className="sticky top-4">
            <CardHeader>
              <CardTitle>Editor & Preview</CardTitle>
              <CardDescription>
                Compose your prompt with variable interpolation
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Prompt Editor */}
              <div>
                <Label>Prompt</Label>
                <PromptEditor
                  value={systemPrompt}
                  onChange={onChange}
                  height="400px"
                  placeholder="Enter your system prompt... Use {{variable}} for dynamic values."
                />
              </div>

              {/* Computed Preview */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <Label>Computed Preview</Label>
                  <div className="flex gap-2">
                    {validationIssues.length > 0 && (
                      <span className="text-xs text-yellow-600">{validationIssues.length} warnings</span>
                    )}
                  </div>
                </div>
                <div className="p-4 bg-muted/50 border rounded-lg">
                  <pre className="text-sm whitespace-pre-wrap break-words font-mono text-muted-foreground">
                    {systemPrompt || '<empty prompt>'}
                  </pre>
                </div>

              {/* Computed Values */}
              <div>
                <Label>Computed Variable Values</Label>
                <div className="space-y-2 p-4 bg-muted/30 rounded-lg">
                  {Object.entries(computedPreview).length > 0 || !systemPrompt ? (
                    <div className="space-y-2">
                      <div className="text-xs text-muted-foreground mb-1">Variables used in prompt:</div>
                      {Object.entries(computedPreview).map(([key, value]) => (
                        <div key={key} className="flex items-center justify-between p-2 bg-background rounded border">
                          <code className="text-xs font-mono bg-muted px-2 py-1 rounded">
                            {key}
                          </code>
                          <span className="text-sm">{value || '<undefined>'}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-muted-foreground text-center">
                      Select variables to see computed values
                    </p>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Quick Insert Panel */}
          {allSelectedCount > 0 && (
            <Card className="mt-4">
              <CardContent className="space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="font-semibold">Quick Insert</h4>
                    <Badge variant="secondary" className="ml-2">
                      {allSelectedCount} selected
                    </Badge>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setShowQuickInsert(!showQuickInsert)}
                  >
                    {showQuickInsert ? 'Hide' : 'Show'}
                  </Button>
                </div>

                {showQuickInsert && (
                  <div className="space-y-2">
                    <p className="text-sm text-muted-foreground">
                      Select where to insert variables:
                    </p>
                    {Object.entries(selectedVars).map(([scope, vars]) => (
                      vars.length > 0 && (
                        <div key={scope} className="space-y-2">
                          <div className="text-xs font-medium text-muted-foreground uppercase">{scope}</div>
                          <div className="flex flex-wrap gap-2">
                            {vars.map((v, index) => (
                              <Button
                                key={v}
                                variant="outline"
                                size="sm"
                                onClick={() => insertVariable(scope, index)}
                              >
                                <Plus className="h-3 w-3 mr-2" />
                                {{{v}}}
                              </Button>
                            ))}
                          </div>
                        </div>
                      )
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
