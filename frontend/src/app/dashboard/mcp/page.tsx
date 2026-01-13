'use client'

/**
 * MCP Servers Management Page
 *
 * Features:
 * - List all MCP servers
 * - Create new servers
 * - Edit/delete servers
 * - View server tools
 * - Health check monitoring
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Search, Server, Trash2, Pencil, Loader2, Activity, RefreshCw, Settings } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { apiClient } from '@/lib/api'
import type { MCPServer, MCPTool } from '@/types'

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
            during conversations. Examples include:
          </p>
          <ul className="text-sm text-muted-foreground space-y-2 list-disc list-inside">
            <li>Social media analytics (Instagram, Facebook, Twitter)</li>
            <li>Database queries and operations</li>
            <li>File system operations</li>
            <li>API integrations (Weather, Maps, etc.)</li>
            <li>Custom business logic and workflows</li>
          </ul>
          <p className="text-sm text-muted-foreground">
            Each MCP server exposes tools that agents can discover and use automatically.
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

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader className="flex flex-row items-start justify-between space-y-0">
        <div className="flex-1">
          <CardTitle className="text-lg mb-2">{server.name}</CardTitle>
          <div className="flex gap-2 flex-wrap">
            <Badge variant={server.enabled ? 'default' : 'secondary'} className="text-xs">
              {server.enabled ? 'Enabled' : 'Disabled'}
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
        <p className="text-xs text-muted-foreground mb-4">
          URL: {server.url}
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
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [url, setUrl] = useState('')
  const [timeout, setTimeout] = useState('30')
  const [error, setError] = useState<string | null>(null)

  const createMutation = useMutation({
    mutationFn: (data: any) => apiClient.createMCPServer(data),
    onSuccess: () => {
      onSuccess()
    },
    onError: (err: any) => {
      setError(err.message || 'Failed to create server')
    },
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    if (!name || !description || !url) {
      setError('All fields are required')
      return
    }

    await createMutation.mutateAsync({
      name,
      description,
      url,
      timeout: parseInt(timeout),
      enabled: true,
    })
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
      <Card className="max-w-md w-full">
        <CardHeader>
          <CardTitle>Add MCP Server</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-sm font-medium">Name</label>
              <Input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Social Analytics Server"
              />
            </div>
            <div>
              <label className="text-sm font-medium">Description</label>
              <Input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Provides Instagram and Facebook analytics"
              />
            </div>
            <div>
              <label className="text-sm font-medium">URL</label>
              <Input
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="http://mcp-server:8000"
              />
            </div>
            <div>
              <label className="text-sm font-medium">Timeout (seconds)</label>
              <Input
                type="number"
                value={timeout}
                onChange={(e) => setTimeout(e.target.value)}
                min="5"
                max="300"
              />
            </div>
            {error && (
              <p className="text-sm text-destructive">{error}</p>
            )}
            <div className="flex justify-end gap-2">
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
