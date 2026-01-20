'use client'

/**
 * MCP Servers Management Page
 *
 * Features:
 * - List all MCP servers
 * - Create new servers (Simple or Advanced JSON config)
 * - Edit/delete servers
 * - View server tools
 * - Health check monitoring
 * - Support for both HTTP and STDIO transports
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Search, Server, Trash2, Loader2, Activity, Settings, Code, Globe, Terminal } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import { apiClient } from '@/lib/api'
import type { MCPServer, MCPTool, CreateMCPServerRequest, MCPTransportType, MCPAdvancedConfig } from '@/types'

export default function MCPServersPage() {
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedServer, setSelectedServer] = useState<MCPServer | null>(null)
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [showToolsDialog, setShowToolsDialog] = useState(false)
  const queryClient = useQueryClient()

  // Fetch MCP servers
  const { data: servers = [], isLoading, error } = useQuery({
    queryKey: ['mcp-servers'],
    queryFn: () => apiClient.getMCPServers(),
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiClient.deleteMCPServer(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['mcp-servers'] })
    },
  })

  // Health check mutation
  const healthCheckMutation = useMutation({
    mutationFn: () => apiClient.checkAllMCPServersHealth(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['mcp-servers'] })
    },
  })

  const filteredServers = servers.filter((server) =>
    server.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    server.description.toLowerCase().includes(searchQuery.toLowerCase())
  )

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin mx-auto text-primary" />
          <p className="text-muted-foreground">Loading MCP servers...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Card>
          <CardContent className="p-6">
            <p className="text-destructive">Failed to load MCP servers. Please try again.</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">MCP Servers</h1>
          <p className="text-muted-foreground mt-2">
            Manage Model Context Protocol servers and their tools
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => healthCheckMutation.mutate()}
            disabled={healthCheckMutation.isPending}
          >
            {healthCheckMutation.isPending ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                Checking...
              </>
            ) : (
              <>
                <Activity className="h-4 w-4 mr-2" />
                Check Health
              </>
            )}
          </Button>
          <Button onClick={() => setShowCreateDialog(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Add Server
          </Button>
        </div>
      </div>

      {/* Search */}
      <div className="flex items-center gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search servers..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
          />
        </div>
      </div>

      {/* Servers Grid */}
      {filteredServers.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Server className="h-12 w-12 text-muted-foreground mb-4" />
            <h3 className="text-lg font-semibold mb-2">No MCP servers yet</h3>
            <p className="text-sm text-muted-foreground mb-6 text-center max-w-md">
              Add an MCP server to extend your agents with custom tools and capabilities.
            </p>
            <Button onClick={() => setShowCreateDialog(true)}>
              <Plus className="h-4 w-4 mr-2" />
              Add Your First Server
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredServers.map((server) => (
            <MCPServerCard
              key={server._id}
              server={server}
              onDelete={(id) => deleteMutation.mutate(id)}
              onViewTools={() => {
                setSelectedServer(server)
                setShowToolsDialog(true)
              }}
            />
          ))}
        </div>
      )}

      {/* Create Server Dialog */}
      {showCreateDialog && (
        <CreateMCPServerDialog
          onClose={() => setShowCreateDialog(false)}
          onSuccess={() => {
            setShowCreateDialog(false)
            queryClient.invalidateQueries({ queryKey: ['mcp-servers'] })
          }}
        />
      )}

      {/* Tools Dialog */}
      {showToolsDialog && selectedServer && (
        <MCPToolsDialog
          server={selectedServer}
          onClose={() => {
            setShowToolsDialog(false)
            setSelectedServer(null)
          }}
        />
      )}

      {/* Info Card */}
      <Card>
        <CardHeader>
          <CardTitle>About MCP Servers</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-muted-foreground">
            MCP (Model Context Protocol) servers provide external tools that your agents can use
            during conversations. This platform supports two transport types:
          </p>
          <div className="grid md:grid-cols-2 gap-4">
            <div className="border rounded-lg p-4">
              <div className="flex items-center gap-2 mb-2">
                <Globe className="h-5 w-5 text-blue-500" />
                <h4 className="font-semibold">HTTP Transport</h4>
              </div>
              <p className="text-sm text-muted-foreground">
                Connect to remote MCP servers via HTTP/SSE. Ideal for shared servers,
                cloud deployments, and existing MCP services.
              </p>
            </div>
            <div className="border rounded-lg p-4">
              <div className="flex items-center gap-2 mb-2">
                <Terminal className="h-5 w-5 text-green-500" />
                <h4 className="font-semibold">STDIO Transport</h4>
              </div>
              <p className="text-sm text-muted-foreground">
                Spawn local MCP servers as subprocesses. Ideal for local tools,
                custom scripts, and development environments.
              </p>
            </div>
          </div>
          <p className="text-sm text-muted-foreground">
            Use the &quot;Advanced JSON&quot; mode to configure servers with full MCP-compliant settings.
          </p>
        </CardContent>
      </Card>
    </div>
  )
}

function MCPServerCard({
  server,
  onDelete,
  onViewTools,
}: {
  server: MCPServer
  onDelete: (id: string) => void
  onViewTools: () => void
}) {
  const [isDeleting, setIsDeleting] = useState(false)
  const [isCheckingHealth, setIsCheckingHealth] = useState(false)
  const [healthStatus, setHealthStatus] = useState<'unknown' | 'healthy' | 'unhealthy'>('unknown')

  const handleDelete = async () => {
    if (!confirm(`Are you sure you want to delete "${server.name}"?`)) {
      return
    }

    setIsDeleting(true)
    try {
      await onDelete(server._id)
    } catch (error) {
      console.error('Failed to delete server:', error)
      alert('Failed to delete server')
    } finally {
      setIsDeleting(false)
    }
  }

  const handleCheckHealth = async () => {
    setIsCheckingHealth(true)
    try {
      const result = await apiClient.checkMCPServerHealth(server._id)
      setHealthStatus(result.is_healthy ? 'healthy' : 'unhealthy')
    } catch (error) {
      setHealthStatus('unhealthy')
    } finally {
      setIsCheckingHealth(false)
    }
  }

  // Determine transport type (handle legacy servers without transport field)
  const transport = server.transport || (server.url ? 'http' : 'stdio')
  const isHttp = transport === 'http'

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader className="flex flex-row items-start justify-between space-y-0">
        <div className="flex-1">
          <CardTitle className="text-lg mb-2">{server.name}</CardTitle>
          <div className="flex gap-2 flex-wrap">
            <Badge variant={server.enabled ? 'default' : 'secondary'} className="text-xs">
              {server.enabled ? 'Enabled' : 'Disabled'}
            </Badge>
            <Badge variant="outline" className="text-xs">
              {isHttp ? (
                <><Globe className="h-3 w-3 mr-1" /> HTTP</>
              ) : (
                <><Terminal className="h-3 w-3 mr-1" /> STDIO</>
              )}
            </Badge>
            {healthStatus !== 'unknown' && (
              <Badge
                variant={healthStatus === 'healthy' ? 'default' : 'destructive'}
                className="text-xs"
              >
                {healthStatus === 'healthy' ? 'Healthy' : 'Unhealthy'}
              </Badge>
            )}
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-muted-foreground line-clamp-2 mb-4">
          {server.description}
        </p>
        <p className="text-xs text-muted-foreground mb-4 font-mono truncate">
          {isHttp ? server.url : `${server.command} ${server.args?.join(' ') || ''}`}
        </p>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={onViewTools}>
            <Settings className="h-3 w-3 mr-2" />
            View Tools
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleCheckHealth}
            disabled={isCheckingHealth}
          >
            {isCheckingHealth ? (
              <Loader2 className="h-3 w-3 animate-spin" />
            ) : (
              <Activity className="h-3 w-3" />
            )}
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleDelete}
            disabled={isDeleting}
          >
            {isDeleting ? (
              <Loader2 className="h-3 w-3 animate-spin" />
            ) : (
              <Trash2 className="h-3 w-3" />
            )}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

function CreateMCPServerDialog({
  onClose,
  onSuccess,
}: {
  onClose: () => void
  onSuccess: () => void
}) {
  const [configMode, setConfigMode] = useState<'simple' | 'advanced'>('simple')
  const [transport, setTransport] = useState<MCPTransportType>('http')

  // Simple mode fields
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  // HTTP fields
  const [url, setUrl] = useState('')
  const [timeout, setTimeout] = useState('30')
  const [headers, setHeaders] = useState('')
  // STDIO fields
  const [command, setCommand] = useState('')
  const [args, setArgs] = useState('')
  const [env, setEnv] = useState('')
  const [cwd, setCwd] = useState('')

  // Advanced mode
  const [advancedJson, setAdvancedJson] = useState(
    JSON.stringify(
      {
        "type": "streamable",
        "url": "https://example.com/mcp",
        "headers": {
          "X-API-KEY": "your-api-key"
        }
      },
      null,
      2
    )
  )

  const [error, setError] = useState<string | null>(null)

  const createMutation = useMutation({
    mutationFn: (data: CreateMCPServerRequest) => apiClient.createMCPServer(data),
    onSuccess: () => {
      onSuccess()
    },
    onError: (err: any) => {
      setError(err.message || 'Failed to create server')
    },
  })

  const handleSubmitSimple = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    if (!name || !description) {
      setError('Name and description are required')
      return
    }

    const data: CreateMCPServerRequest = {
      name,
      description,
      transport,
      enabled: true,
    }

    if (transport === 'http') {
      if (!url) {
        setError('URL is required for HTTP transport')
        return
      }
      data.url = url
      data.timeout = parseInt(timeout)
      if (headers.trim()) {
        try {
          data.headers = JSON.parse(headers)
        } catch (e) {
          setError('Invalid headers JSON format')
          return
        }
      }
    } else {
      if (!command) {
        setError('Command is required for STDIO transport')
        return
      }
      data.command = command
      if (args.trim()) {
        data.args = args.split(' ').filter(a => a.trim())
      }
      if (env.trim()) {
        try {
          data.env = JSON.parse(env)
        } catch (e) {
          setError('Invalid environment variables JSON format')
          return
        }
      }
      if (cwd.trim()) {
        data.cwd = cwd
      }
    }

    await createMutation.mutateAsync(data)
  }

  const handleSubmitAdvanced = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    if (!name || !description) {
      setError('Name and description are required')
      return
    }

    let config: MCPAdvancedConfig
    try {
      config = JSON.parse(advancedJson)
    } catch (e) {
      setError('Invalid JSON configuration')
      return
    }

    // Build request from advanced config
    const data: CreateMCPServerRequest = {
      name,
      description,
      enabled: true,
    }

    // Determine transport from config type
    const configType = config.type || 'streamable'
    if (configType === 'stdio') {
      data.transport = 'stdio'
      data.command = config.command
      data.args = config.args
      data.env = config.env
      data.cwd = config.cwd
    } else {
      // streamable or sse -> http transport
      data.transport = 'http'
      data.url = config.url
      data.headers = config.headers
      data.timeout = config.timeout || 30
    }

    await createMutation.mutateAsync(data)
  }

  const exampleConfigs = {
    streamable: {
      type: "streamable",
      url: "https://example.com/mcp",
      headers: {
        "X-API-KEY": "your-api-key"
      }
    },
    sse: {
      type: "sse",
      url: "http://localhost:8001/sse",
      headers: {}
    },
    stdio: {
      type: "stdio",
      command: "python",
      args: ["mcp_server.py"],
      env: {
        "API_KEY": "your-key"
      }
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
      <Card className="max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <CardHeader>
          <CardTitle>Add MCP Server</CardTitle>
          <CardDescription>
            Configure a new MCP server to extend your agents with external tools
          </CardDescription>
        </CardHeader>
        <CardContent>
          {/* Name and Description - always shown */}
          <div className="space-y-4 mb-6">
            <div>
              <Label htmlFor="name">Server Name</Label>
              <Input
                id="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Social Analytics Server"
              />
            </div>
            <div>
              <Label htmlFor="description">Description</Label>
              <Input
                id="description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Provides Instagram and Facebook analytics"
              />
            </div>
          </div>

          {/* Configuration Mode Tabs */}
          <Tabs value={configMode} onValueChange={(v) => setConfigMode(v as 'simple' | 'advanced')}>
            <TabsList className="grid w-full grid-cols-2 mb-4">
              <TabsTrigger value="simple">
                <Settings className="h-4 w-4 mr-2" />
                Simple
              </TabsTrigger>
              <TabsTrigger value="advanced">
                <Code className="h-4 w-4 mr-2" />
                Advanced JSON
              </TabsTrigger>
            </TabsList>

            <TabsContent value="simple">
              <form onSubmit={handleSubmitSimple} className="space-y-4">
                {/* Transport Type Selection */}
                <div>
                  <Label>Transport Type</Label>
                  <div className="grid grid-cols-2 gap-4 mt-2">
                    <Button
                      type="button"
                      variant={transport === 'http' ? 'default' : 'outline'}
                      className="h-auto py-4 flex flex-col items-center"
                      onClick={() => setTransport('http')}
                    >
                      <Globe className="h-6 w-6 mb-2" />
                      <span className="font-semibold">HTTP</span>
                      <span className="text-xs text-muted-foreground">Remote server</span>
                    </Button>
                    <Button
                      type="button"
                      variant={transport === 'stdio' ? 'default' : 'outline'}
                      className="h-auto py-4 flex flex-col items-center"
                      onClick={() => setTransport('stdio')}
                    >
                      <Terminal className="h-6 w-6 mb-2" />
                      <span className="font-semibold">STDIO</span>
                      <span className="text-xs text-muted-foreground">Local process</span>
                    </Button>
                  </div>
                </div>

                {/* HTTP Fields */}
                {transport === 'http' && (
                  <>
                    <div>
                      <Label htmlFor="url">Server URL</Label>
                      <Input
                        id="url"
                        value={url}
                        onChange={(e) => setUrl(e.target.value)}
                        placeholder="https://example.com/mcp"
                      />
                      <p className="text-xs text-muted-foreground mt-1">
                        The MCP server endpoint (supports streamable HTTP and SSE)
                      </p>
                    </div>
                    <div>
                      <Label htmlFor="timeout">Timeout (seconds)</Label>
                      <Input
                        id="timeout"
                        type="number"
                        value={timeout}
                        onChange={(e) => setTimeout(e.target.value)}
                        min="5"
                        max="300"
                      />
                    </div>
                    <div>
                      <Label htmlFor="headers">Headers (JSON, optional)</Label>
                      <Textarea
                        id="headers"
                        value={headers}
                        onChange={(e) => setHeaders(e.target.value)}
                        placeholder='{"X-API-KEY": "your-api-key"}'
                        className="font-mono text-sm"
                        rows={3}
                      />
                    </div>
                  </>
                )}

                {/* STDIO Fields */}
                {transport === 'stdio' && (
                  <>
                    <div>
                      <Label htmlFor="command">Command</Label>
                      <Input
                        id="command"
                        value={command}
                        onChange={(e) => setCommand(e.target.value)}
                        placeholder="python"
                      />
                      <p className="text-xs text-muted-foreground mt-1">
                        The executable to run (e.g., python, node, npx)
                      </p>
                    </div>
                    <div>
                      <Label htmlFor="args">Arguments (space-separated)</Label>
                      <Input
                        id="args"
                        value={args}
                        onChange={(e) => setArgs(e.target.value)}
                        placeholder="mcp_server.py --port 8000"
                      />
                    </div>
                    <div>
                      <Label htmlFor="env">Environment Variables (JSON, optional)</Label>
                      <Textarea
                        id="env"
                        value={env}
                        onChange={(e) => setEnv(e.target.value)}
                        placeholder='{"API_KEY": "your-key", "DEBUG": "true"}'
                        className="font-mono text-sm"
                        rows={3}
                      />
                    </div>
                    <div>
                      <Label htmlFor="cwd">Working Directory (optional)</Label>
                      <Input
                        id="cwd"
                        value={cwd}
                        onChange={(e) => setCwd(e.target.value)}
                        placeholder="/path/to/mcp-server"
                      />
                    </div>
                  </>
                )}

                {error && (
                  <p className="text-sm text-destructive">{error}</p>
                )}
                <div className="flex justify-end gap-2 pt-4">
                  <Button type="button" variant="outline" onClick={onClose}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={createMutation.isPending}>
                    {createMutation.isPending ? (
                      <>
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                        Creating...
                      </>
                    ) : (
                      'Create Server'
                    )}
                  </Button>
                </div>
              </form>
            </TabsContent>

            <TabsContent value="advanced">
              <form onSubmit={handleSubmitAdvanced} className="space-y-4">
                <div>
                  <Label htmlFor="advanced-json">MCP Configuration (JSON)</Label>
                  <Textarea
                    id="advanced-json"
                    value={advancedJson}
                    onChange={(e) => setAdvancedJson(e.target.value)}
                    className="font-mono text-sm"
                    rows={12}
                  />
                  <p className="text-xs text-muted-foreground mt-1">
                    Full MCP-compliant configuration in JSON format
                  </p>
                </div>

                {/* Example Configs */}
                <div>
                  <Label className="text-xs text-muted-foreground">Load Example:</Label>
                  <div className="flex gap-2 mt-1">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setAdvancedJson(JSON.stringify(exampleConfigs.streamable, null, 2))}
                    >
                      Streamable HTTP
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setAdvancedJson(JSON.stringify(exampleConfigs.sse, null, 2))}
                    >
                      SSE
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setAdvancedJson(JSON.stringify(exampleConfigs.stdio, null, 2))}
                    >
                      STDIO
                    </Button>
                  </div>
                </div>

                {error && (
                  <p className="text-sm text-destructive">{error}</p>
                )}
                <div className="flex justify-end gap-2 pt-4">
                  <Button type="button" variant="outline" onClick={onClose}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={createMutation.isPending}>
                    {createMutation.isPending ? (
                      <>
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                        Creating...
                      </>
                    ) : (
                      'Create Server'
                    )}
                  </Button>
                </div>
              </form>
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>
    </div>
  )
}

function MCPToolsDialog({
  server,
  onClose,
}: {
  server: MCPServer
  onClose: () => void
}) {
  const { data: tools = [], isLoading } = useQuery({
    queryKey: ['mcp-tools', server._id],
    queryFn: () => apiClient.getMCPServerTools(server._id, true),
  })

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
      <Card className="max-w-2xl w-full max-h-[80vh] overflow-y-auto">
        <CardHeader>
          <CardTitle>Tools from {server.name}</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin" />
            </div>
          ) : tools.length === 0 ? (
            <p className="text-sm text-muted-foreground text-center py-8">
              No tools found on this server
            </p>
          ) : (
            <div className="space-y-4">
              {tools.map((tool) => (
                <div key={tool.name} className="border rounded-lg p-4">
                  <h3 className="font-semibold mb-2">{tool.name}</h3>
                  <p className="text-sm text-muted-foreground mb-3">
                    {tool.description}
                  </p>
                  {Object.keys(tool.parameters).length > 0 && (
                    <div>
                      <p className="text-sm font-medium mb-2">Parameters:</p>
                      <div className="space-y-1">
                        {Object.entries(tool.parameters).map(([name, param]) => (
                          <div key={name} className="text-sm">
                            <span className="font-mono">{name}</span>
                            {param.required && (
                              <Badge variant="destructive" className="ml-2 text-xs">
                                required
                              </Badge>
                            )}
                            <span className="text-muted-foreground ml-2">
                              ({param.type}) - {param.description}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
          <div className="flex justify-end mt-4">
            <Button onClick={onClose}>Close</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
