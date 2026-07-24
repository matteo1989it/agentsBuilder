'use client'

import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ChevronDown, ChevronRight, Plus, Search, RefreshCw, X, Info, Code, Copy } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible'
import { apiClient } from '@/lib/api'
import type { Variables, VariableSchema } from '@/types'
import { cn } from '@/lib/utils'

interface VariableValue {
  key: string
  value: any
  schema?: VariableSchema
  computed?: string
  scope: 'system' | 'organization' | 'agent' | 'user' | 'session' | 'context'
}

interface VariableManagerProps {
  systemPrompt: string
  onChange: (prompt: string) => void
  agentId?: string
  userId?: string
  sessionId?: string
  contextId?: string
}

const DEFAULT_SYSTEM_VARS = {
  'system.current_date': 'Current Date',
  'system.current_time': 'Current Time',
  'system.timestamp': 'Timestamp',
}

export function VariableManager({ systemPrompt, onChange, agentId, userId, sessionId, contextId }: VariableManagerProps) {
  const [isExpanded, setIsExpanded] = useState<Record<string, boolean>>({})
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedScope, setSelectedScope] = useState<string>('all')
  const [availableVars, setAvailableVars] = useState<Record<string, VariableValue[]>>({})
  const [selectedVars, setSelectedVars] = useState<Record<string, string[]>>({})

  // Initialize available variables
  useEffect(() => {
    const vars: Record<string, VariableValue[]> = {}
    
    // Add system variables
    Object.entries(DEFAULT_SYSTEM_VARS).forEach(([key, label]) => {
      vars.system = vars.system || []
      vars.system.push({ key, value: label, scope: 'system' as const })
    })

    setAvailableVars(vars)
  }, [])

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

  const computeVariableValue = (scope: string, key: string): string => {
    const vars = availableVars[scope] || []
    const variable = vars.find(v => v.key === key)
    if (!variable) return '{{undefined}}'
    
    const now = new Date()
    switch (key) {
      case 'system.current_date':
        return now.toISOString().split('T')[0]
      case 'system.current_time':
        return now.toTimeString()
      case 'system.timestamp':
        return now.getTime().toString()
      default:
        return String(variable.value || '')
    }
  }

  const filteredScopes = Object.entries(availableVars).filter(([scope, vars]) => {
    if (selectedScope === 'all') {
      // Show scopes with variables that match search
      const searchLower = searchQuery.toLowerCase()
      if (searchLower === '') return vars.length > 0
      return vars.some(v => 
        v.key.toLowerCase().includes(searchLower) ||
        (typeof v.value === 'string' && v.value.toLowerCase().includes(searchLower))
      )
    }
    return scope === selectedScope && vars.length > 0
  })

  const scopeColors: Record<string, string> = {
    system: 'bg-purple-50 border-purple-200',
    organization: 'bg-blue-50 border-blue-200',
    agent: 'bg-green-50 border-green-200',
    user: 'bg-orange-50 border-orange-200',
    session: 'bg-yellow-50 border-yellow-200',
    context: 'bg-pink-50 border-pink-200',
  }

  const scopeIcons: Record<string, React.ReactNode> = {
    system: 'System',
    organization: 'Organization',
    agent: 'Agent',
    user: 'User',
    session: 'Session',
    context: 'Context',
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-semibold">Available Variables</h3>
        <Button variant="ghost" size="sm">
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
          className="pl-10"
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

      {/* Variable Scopes */}
      {filteredScopes.length === 0 && (
        <Card className="p-6">
          <CardContent className="text-center">
            <Info className="h-12 w-12 mx-auto text-muted-foreground mb-3" />
            <p className="text-muted-foreground">No variables available</p>
          </CardContent>
        </Card>
      )}

      {filteredScopes.map(([scope, vars]) => {
        const scopeCount = vars.length
        const isExpandedScope = isExpanded[scope]
        const selectedScopeVars = selectedVars[scope] || []

        return (
          <Card key={scope} className={cn('transition-all duration-200', scopeColors[scope])}>
            <Collapsible open={isExpandedScope} onOpenChange={() => toggleExpand(scope)}>
              <CollapsibleTrigger className="hover:shadow-md w-full">
                <CardHeader className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold">{scopeIcons[scope]}</span>
                    <span className="font-medium">{scope}</span>
                    <Badge variant="secondary" className="ml-2">
                      {scopeCount} variables
                    </Badge>
                  </div>
                  {isExpandedScope ? (
                    <ChevronDown className="h-4 w-4 text-muted-foreground" />
                  ) : (
                    <ChevronRight className="h-4 w-4 text-muted-foreground" />
                  )}
                </CardHeader>
              </CollapsibleTrigger>
              <CollapsibleContent>
                <CardContent className="pt-0">
                  {vars.length === 0 ? (
                    <p className="text-sm text-muted-foreground text-center py-4">
                      No variables in this scope
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {vars
                        .filter((variable: VariableValue) => {
                          const searchLower = searchQuery.toLowerCase()
                          return (
                            searchLower === '' ||
                            variable.key.toLowerCase().includes(searchLower) ||
                            (typeof variable.value === 'string' && variable.value.toLowerCase().includes(searchLower))
                          )
                        })
                        .map((variable: VariableValue) => {
                        const isSelected = selectedScopeVars.includes(variable.key)
                        const computedValue = computeVariableValue(scope, variable.key)
                        
                        return (
                          <div
                            key={variable.key}
                            className={cn(
                              'flex items-center gap-3 p-2 rounded-lg border-2 hover:bg-accent transition-all cursor-pointer',
                              isSelected && 'bg-primary/10 border-primary/50'
                            )}
                            onClick={() => toggleVarSelection(scope, variable.key)}
                          >
                            <Checkbox
                              checked={isSelected}
                              onCheckedChange={() => toggleVarSelection(scope, variable.key)}
                              onClick={(e) => e.stopPropagation()}
                              className="h-4 w-4"
                            />
                            <div className="flex-1 min-w-0">
                              <div className="font-medium text-sm">{variable.key}</div>
                              <div className="flex items-center gap-2">
                                <span className="text-xs text-muted-foreground">
                                  {computedValue}
                                </span>
                                <Badge variant="outline" className="text-xs">
                                  {scope}
                                </Badge>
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
              </CollapsibleContent>
            </Collapsible>
          </Card>
        )
      })}
    </div>
  )
}