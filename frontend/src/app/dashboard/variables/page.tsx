'use client'

import { useState, useEffect } from 'react'
import { Save, Plus, Trash2, Loader2 } from 'lucide-react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { apiClient } from '@/lib/api'
import type { VariableSchema, VariableHistoryEntry } from '@/types'

interface Variable {
  key: string
  value: string
}

export default function VariablesPage() {
  const queryClient = useQueryClient()
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  // Fetch user variables
  const { data: userVariables, isLoading: loadingUser } = useQuery({
    queryKey: ['userVariables'],
    queryFn: () => apiClient.getUserVariables(),
  })

  const { data: currentUser } = useQuery({
    queryKey: ['currentUser'],
    queryFn: () => apiClient.getCurrentUser(),
  })

  // Fetch organization variables
  const { data: orgVariables, isLoading: loadingOrg } = useQuery({
    queryKey: ['orgVariables'],
    queryFn: () => apiClient.getOrganizationVariables(),
  })

  // Local state for editing
  const [userVars, setUserVars] = useState<Variable[]>([])
  const [newUserKey, setNewUserKey] = useState('')
  const [newUserValue, setNewUserValue] = useState('')

  const [orgVars, setOrgVars] = useState<Variable[]>([])
  const [newOrgKey, setNewOrgKey] = useState('')
  const [newOrgValue, setNewOrgValue] = useState('')

  const [schemaScope, setSchemaScope] = useState<'organization' | 'user'>('organization')
  const [schemaList, setSchemaList] = useState<VariableSchema[]>([])
  const [schemaKey, setSchemaKey] = useState('')
  const [schemaType, setSchemaType] = useState<'string' | 'number' | 'boolean' | 'object' | 'array'>('string')
  const [schemaRequired, setSchemaRequired] = useState(false)

  const scopeId = schemaScope === 'organization'
    ? (process.env.NEXT_PUBLIC_DEFAULT_ORG_ID || 'default-org')
    : (currentUser?._id || '')

  const { data: schemaResponse, isLoading: loadingSchemas } = useQuery({
    queryKey: ['variableSchemas', schemaScope, scopeId],
    queryFn: () => apiClient.getVariableDefinitions(schemaScope, scopeId),
    enabled: Boolean(scopeId),
  })

  const { data: historyResponse, isLoading: loadingHistory } = useQuery({
    queryKey: ['variableHistory', schemaScope, scopeId],
    queryFn: () => apiClient.getVariableHistory(schemaScope, scopeId),
    enabled: Boolean(scopeId),
  })

  // Initialize local state from API data
  useEffect(() => {
    if (userVariables) {
      const vars = Object.entries(userVariables).map(([key, value]) => ({
        key,
        value: String(value),
      }))
      setUserVars(vars)
    }
  }, [userVariables])

  useEffect(() => {
    if (orgVariables) {
      const vars = Object.entries(orgVariables).map(([key, value]) => ({
        key,
        value: String(value),
      }))
      setOrgVars(vars)
    }
  }, [orgVariables])

  useEffect(() => {
    if (schemaResponse?.schemas) {
      setSchemaList(schemaResponse.schemas)
    }
  }, [schemaResponse])

  // Update mutations
  const updateUserVarsMutation = useMutation({
    mutationFn: (variables: Record<string, any>) =>
      apiClient.updateUserVariables(variables),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['userVariables'] })
      setSuccess(true)
      setTimeout(() => setSuccess(false), 3000)
    },
  })

  const updateOrgVarsMutation = useMutation({
    mutationFn: (variables: Record<string, any>) =>
      apiClient.updateOrganizationVariables(variables),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['orgVariables'] })
      setSuccess(true)
      setTimeout(() => setSuccess(false), 3000)
    },
  })

  const updateSchemaMutation = useMutation({
    mutationFn: (schemas: VariableSchema[]) =>
      apiClient.updateVariableDefinitions(schemaScope, scopeId, schemas),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['variableSchemas'] })
      setSuccess(true)
      setTimeout(() => setSuccess(false), 3000)
    },
  })

  const handleAddUserVar = () => {
    if (newUserKey && newUserValue) {
      setUserVars([...userVars, { key: newUserKey, value: newUserValue }])
      setNewUserKey('')
      setNewUserValue('')
    }
  }

  const handleRemoveUserVar = (key: string) => {
    setUserVars(userVars.filter((v) => v.key !== key))
  }

  const handleUpdateUserVar = (key: string, value: string) => {
    setUserVars(userVars.map((v) => (v.key === key ? { ...v, value } : v)))
  }

  const handleAddOrgVar = () => {
    if (newOrgKey && newOrgValue) {
      setOrgVars([...orgVars, { key: newOrgKey, value: newOrgValue }])
      setNewOrgKey('')
      setNewOrgValue('')
    }
  }

  const handleRemoveOrgVar = (key: string) => {
    setOrgVars(orgVars.filter((v) => v.key !== key))
  }

  const handleUpdateOrgVar = (key: string, value: string) => {
    setOrgVars(orgVars.map((v) => (v.key === key ? { ...v, value } : v)))
  }

  const handleAddSchema = () => {
    if (!schemaKey) return
    if (schemaList.some((schema) => schema.key === schemaKey)) return

    const nextList = [...schemaList, {
      key: schemaKey,
      data_type: schemaType,
      required: schemaRequired,
    }]

    setSchemaList(nextList)
    setSchemaKey('')
    setSchemaRequired(false)
  }

  const handleRemoveSchema = (key: string) => {
    setSchemaList(schemaList.filter((schema) => schema.key !== key))
  }

  const handleSaveSchemas = async () => {
    if (!scopeId) return
    await updateSchemaMutation.mutateAsync(schemaList)
  }

  const handleSave = async () => {
    setIsSaving(true)
    setError(null)

    try {
      // Convert arrays back to objects
      const userVarsObj = userVars.reduce((acc, v) => ({ ...acc, [v.key]: v.value }), {})
      const orgVarsObj = orgVars.reduce((acc, v) => ({ ...acc, [v.key]: v.value }), {})

      // Save both in parallel
      await Promise.all([
        updateUserVarsMutation.mutateAsync(userVarsObj),
        updateOrgVarsMutation.mutateAsync(orgVarsObj),
      ])
    } catch (err: any) {
      setError(err.message || 'Failed to save variables')
    } finally {
      setIsSaving(false)
    }
  }

  if (loadingUser || loadingOrg) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin mx-auto text-primary" />
          <p className="text-muted-foreground">Loading variables...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Variables</h1>
          <p className="text-muted-foreground mt-2">
            Manage variables across different scopes
          </p>
        </div>
        <Button onClick={handleSave} disabled={isSaving}>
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

      {/* Status messages */}
      {error && (
        <Card className="border-destructive">
          <CardContent className="p-4">
            <p className="text-sm text-destructive">{error}</p>
          </CardContent>
        </Card>
      )}

      {success && (
        <Card className="border-green-500">
          <CardContent className="p-4">
            <p className="text-sm text-green-600">Variables saved successfully!</p>
          </CardContent>
        </Card>
      )}

      {/* Variable Scopes Info */}
      <Card>
        <CardHeader>
          <CardTitle>Variable Scopes</CardTitle>
          <CardDescription>
            Variables are resolved in order of priority (highest to lowest)
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-2 md:grid-cols-3">
            <div className="p-3 border rounded-lg">
              <Badge className="mb-2">1. Context</Badge>
              <p className="text-sm text-muted-foreground">
                Runtime variables passed in API calls
              </p>
            </div>
            <div className="p-3 border rounded-lg">
              <Badge className="mb-2">2. Session</Badge>
              <p className="text-sm text-muted-foreground">
                Temporary conversation state (24h TTL)
              </p>
            </div>
            <div className="p-3 border rounded-lg">
              <Badge className="mb-2">3. User</Badge>
              <p className="text-sm text-muted-foreground">
                User profile and preferences
              </p>
            </div>
            <div className="p-3 border rounded-lg">
              <Badge variant="secondary" className="mb-2">4. Agent</Badge>
              <p className="text-sm text-muted-foreground">
                Agent-specific configuration
              </p>
            </div>
            <div className="p-3 border rounded-lg">
              <Badge variant="secondary" className="mb-2">5. Organization</Badge>
              <p className="text-sm text-muted-foreground">
                Organization-wide settings
              </p>
            </div>
            <div className="p-3 border rounded-lg">
              <Badge variant="outline" className="mb-2">6. System</Badge>
              <p className="text-sm text-muted-foreground">
                Built-in platform variables
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Tabs defaultValue="user" className="space-y-4">
        <TabsList>
          <TabsTrigger value="user">User Variables</TabsTrigger>
          <TabsTrigger value="organization">Organization Variables</TabsTrigger>
          <TabsTrigger value="system">System Variables</TabsTrigger>
          <TabsTrigger value="schemas">Schemas</TabsTrigger>
          <TabsTrigger value="history">History</TabsTrigger>
        </TabsList>

        {/* User Variables Tab */}
        <TabsContent value="user">
          <Card>
            <CardHeader>
              <CardTitle>User Variables</CardTitle>
              <CardDescription>
                Your personal variables used across all agents
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Existing variables */}
              <div className="space-y-3">
                {userVars.map((variable) => (
                  <div key={variable.key} className="flex gap-2">
                    <Input
                      value={variable.key}
                      disabled
                      className="flex-1"
                    />
                    <Input
                      value={variable.value}
                      onChange={(e) => handleUpdateUserVar(variable.key, e.target.value)}
                      className="flex-[2]"
                    />
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleRemoveUserVar(variable.key)}
                    >
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  </div>
                ))}
              </div>

              {/* Add new variable */}
              <div className="pt-4 border-t">
                <h4 className="font-medium mb-3">Add New Variable</h4>
                <div className="flex gap-2">
                  <Input
                    placeholder="Variable key"
                    value={newUserKey}
                    onChange={(e) => setNewUserKey(e.target.value)}
                    className="flex-1"
                  />
                  <Input
                    placeholder="Variable value"
                    value={newUserValue}
                    onChange={(e) => setNewUserValue(e.target.value)}
                    className="flex-[2]"
                  />
                  <Button onClick={handleAddUserVar}>
                    <Plus className="h-4 w-4 mr-2" />
                    Add
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Organization Variables Tab */}
        <TabsContent value="organization">
          <Card>
            <CardHeader>
              <CardTitle>Organization Variables</CardTitle>
              <CardDescription>
                Organization-wide variables (admin only)
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {/* Existing variables */}
              <div className="space-y-3">
                {orgVars.map((variable) => (
                  <div key={variable.key} className="flex gap-2">
                    <Input
                      value={variable.key}
                      disabled
                      className="flex-1"
                    />
                    <Input
                      value={variable.value}
                      onChange={(e) => handleUpdateOrgVar(variable.key, e.target.value)}
                      className="flex-[2]"
                    />
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleRemoveOrgVar(variable.key)}
                    >
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  </div>
                ))}
              </div>

              {/* Add new variable */}
              <div className="pt-4 border-t">
                <h4 className="font-medium mb-3">Add New Variable</h4>
                <div className="flex gap-2">
                  <Input
                    placeholder="Variable key"
                    value={newOrgKey}
                    onChange={(e) => setNewOrgKey(e.target.value)}
                    className="flex-1"
                  />
                  <Input
                    placeholder="Variable value"
                    value={newOrgValue}
                    onChange={(e) => setNewOrgValue(e.target.value)}
                    className="flex-[2]"
                  />
                  <Button onClick={handleAddOrgVar}>
                    <Plus className="h-4 w-4 mr-2" />
                    Add
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* System Variables Tab */}
        <TabsContent value="system">
          <Card>
            <CardHeader>
              <CardTitle>System Variables</CardTitle>
              <CardDescription>
                Built-in variables provided by the platform (read-only)
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 border rounded-lg bg-muted/50">
                  <div>
                    <code className="text-sm font-mono">system.current_date</code>
                    <p className="text-xs text-muted-foreground mt-1">
                      Current date (YYYY-MM-DD)
                    </p>
                  </div>
                  <Badge variant="outline">Read-only</Badge>
                </div>
                <div className="flex items-center justify-between p-3 border rounded-lg bg-muted/50">
                  <div>
                    <code className="text-sm font-mono">system.current_time</code>
                    <p className="text-xs text-muted-foreground mt-1">
                      Current time (HH:MM:SS)
                    </p>
                  </div>
                  <Badge variant="outline">Read-only</Badge>
                </div>
                <div className="flex items-center justify-between p-3 border rounded-lg bg-muted/50">
                  <div>
                    <code className="text-sm font-mono">system.current_datetime</code>
                    <p className="text-xs text-muted-foreground mt-1">
                      Full datetime (ISO 8601)
                    </p>
                  </div>
                  <Badge variant="outline">Read-only</Badge>
                </div>
                <div className="flex items-center justify-between p-3 border rounded-lg bg-muted/50">
                  <div>
                    <code className="text-sm font-mono">system.current_timestamp</code>
                    <p className="text-xs text-muted-foreground mt-1">
                      Unix timestamp
                    </p>
                  </div>
                  <Badge variant="outline">Read-only</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Schema Definitions Tab */}
        <TabsContent value="schemas">
          <Card>
            <CardHeader>
              <CardTitle>Variable Schemas</CardTitle>
              <CardDescription>
                Define variable validation rules per scope.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center gap-3">
                <Label className="text-sm">Scope</Label>
                <Select value={schemaScope} onValueChange={(value) => setSchemaScope(value as 'organization' | 'user')}>
                  <SelectTrigger className="w-48">
                    <SelectValue placeholder="Select scope" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="organization">Organization</SelectItem>
                    <SelectItem value="user">User</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {loadingSchemas ? (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Loading schemas...
                </div>
              ) : (
                <div className="space-y-3">
                  {schemaList.map((schema) => (
                    <div key={schema.key} className="flex gap-2 items-center">
                      <Input value={schema.key} disabled className="flex-1" />
                      <Badge variant="outline" className="text-xs">{schema.data_type}</Badge>
                      {schema.required && <Badge className="text-xs">Required</Badge>}
                      <Button variant="ghost" size="icon" onClick={() => handleRemoveSchema(schema.key)}>
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    </div>
                  ))}
                </div>
              )}

              <div className="pt-4 border-t space-y-3">
                <h4 className="font-medium">Add Schema</h4>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                  <Input
                    placeholder="Variable key"
                    value={schemaKey}
                    onChange={(event) => setSchemaKey(event.target.value)}
                  />
                  <Select value={schemaType} onValueChange={(value) => setSchemaType(value as any)}>
                    <SelectTrigger>
                      <SelectValue placeholder="Data type" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="string">String</SelectItem>
                      <SelectItem value="number">Number</SelectItem>
                      <SelectItem value="boolean">Boolean</SelectItem>
                      <SelectItem value="object">Object</SelectItem>
                      <SelectItem value="array">Array</SelectItem>
                    </SelectContent>
                  </Select>
                  <div className="flex items-center gap-2">
                    <Switch checked={schemaRequired} onCheckedChange={setSchemaRequired} />
                    <Label className="text-sm">Required</Label>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button onClick={handleAddSchema} variant="outline">
                    <Plus className="h-4 w-4 mr-2" />
                    Add Schema
                  </Button>
                  <Button onClick={handleSaveSchemas} disabled={updateSchemaMutation.isPending}>
                    {updateSchemaMutation.isPending ? (
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    ) : (
                      <Save className="h-4 w-4 mr-2" />
                    )}
                    Save Schemas
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* History Tab */}
        <TabsContent value="history">
          <Card>
            <CardHeader>
              <CardTitle>Variable History</CardTitle>
              <CardDescription>
                Review recent variable changes per scope.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center gap-3">
                <Label className="text-sm">Scope</Label>
                <Select value={schemaScope} onValueChange={(value) => setSchemaScope(value as 'organization' | 'user')}>
                  <SelectTrigger className="w-48">
                    <SelectValue placeholder="Select scope" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="organization">Organization</SelectItem>
                    <SelectItem value="user">User</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {loadingHistory ? (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Loading history...
                </div>
              ) : (
                <div className="space-y-3">
                  {(historyResponse?.history || []).map((entry: VariableHistoryEntry) => (
                    <div key={entry._id} className="border rounded-lg p-3 text-sm">
                      <div className="flex items-center justify-between">
                        <div className="font-medium">{entry.key}</div>
                        <Badge variant="outline">{new Date(entry.updated_at).toLocaleString()}</Badge>
                      </div>
                      <div className="text-xs text-muted-foreground mt-2">
                        From: {String(entry.old_value ?? '—')} → To: {String(entry.new_value ?? '—')}
                      </div>
                    </div>
                  ))}
                  {(!historyResponse?.history || historyResponse.history.length === 0) && (
                    <p className="text-sm text-muted-foreground">No history available.</p>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
