'use client'

import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Server, ChevronDown, ChevronUp, Loader2, Plus, X, Settings } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { apiClient } from '@/lib/api'
import type { MCPServer, MCPTool, ToolConfig } from '@/types'

interface MCPToolSelectorProps {
  selectedTools: ToolConfig[]
  onToolsChange: (tools: ToolConfig[]) => void
}

export function MCPToolSelector({ selectedTools, onToolsChange }: MCPToolSelectorProps) {
  const [expandedServers, setExpandedServers] = useState<Set<string>>(new Set())
  const [showAddDialog, setShowAddDialog] = useState(false)

  // Fetch MCP servers
  const { data: servers = [], isLoading: isLoadingServers } = useQuery({
    queryKey: ['mcp-servers'],
    queryFn: () => apiClient.getMCPServers(),
  })

  // Get enabled servers
  const enabledServers = servers.filter(s => s.enabled)

  // Get currently selected MCP server IDs
  const selectedMCPServerIds = new Set(
    selectedTools
      .filter(t => t.type === 'mcp_server')
      .map(t => t.config.server_id)
  )

  const toggleServerExpand = (serverId: string) => {
    const newExpanded = new Set(expandedServers)
    if (newExpanded.has(serverId)) {
      newExpanded.delete(serverId)
    } else {
      newExpanded.add(serverId)
    }
    setExpandedServers(newExpanded)
  }

  const addMCPServer = (server: MCPServer) => {
    if (selectedMCPServerIds.has(server._id)) return

    const newTool: ToolConfig = {
      type: 'mcp_server',
      name: server.name,
      config: {
        // MCPServerConfig fields expected by backend
        url: server.url,
        timeout: server.timeout,
        headers: server.headers,
        // Additional metadata for UI
        server_id: server._id,
        server_name: server.name,
      },
    }
    onToolsChange([...selectedTools, newTool])
  }

  const removeMCPServer = (serverId: string) => {
    onToolsChange(
      selectedTools.filter(
        t => !(t.type === 'mcp_server' && t.config.server_id === serverId)
      )
    )
  }

  const removeAllTools = () => {
    onToolsChange([])
  }

  if (isLoadingServers) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
        <span className="ml-2 text-muted-foreground">Loading MCP servers...</span>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Selected Tools Section */}
      {selectedTools.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-medium">Configured Tools ({selectedTools.length})</h4>
            <Button variant="ghost" size="sm" onClick={removeAllTools}>
              Clear All
            </Button>
          </div>
          <div className="space-y-2">
            {selectedTools.map((tool, index) => (
              <div
                key={`${tool.type}-${tool.config.server_id || index}`}
                className="flex items-center justify-between p-3 border rounded-lg bg-muted/30"
              >
                <div className="flex items-center gap-3">
                  <Server className="h-4 w-4 text-muted-foreground" />
                  <div>
                    <p className="font-medium text-sm">{tool.name}</p>
                    <p className="text-xs text-muted-foreground">{tool.type}</p>
                  </div>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    if (tool.type === 'mcp_server' && tool.config.server_id) {
                      removeMCPServer(tool.config.server_id)
                    } else {
                      onToolsChange(selectedTools.filter((_, i) => i !== index))
                    }
                  }}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Add MCP Server Section */}
      <div className="space-y-2">
        <h4 className="text-sm font-medium">Available MCP Servers</h4>
        {enabledServers.length === 0 ? (
          <Card>
            <CardContent className="py-8 text-center">
              <Server className="h-8 w-8 mx-auto text-muted-foreground mb-3" />
              <p className="text-sm text-muted-foreground mb-3">
                No MCP servers available. Configure MCP servers first.
              </p>
              <Button variant="outline" size="sm" asChild>
                <a href="/dashboard/mcp">
                  <Settings className="h-4 w-4 mr-2" />
                  Manage MCP Servers
                </a>
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-2">
            {enabledServers.map((server) => (
              <MCPServerItem
                key={server._id}
                server={server}
                isSelected={selectedMCPServerIds.has(server._id)}
                isExpanded={expandedServers.has(server._id)}
                onToggleExpand={() => toggleServerExpand(server._id)}
                onAdd={() => addMCPServer(server)}
                onRemove={() => removeMCPServer(server._id)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

interface MCPServerItemProps {
  server: MCPServer
  isSelected: boolean
  isExpanded: boolean
  onToggleExpand: () => void
  onAdd: () => void
  onRemove: () => void
}

function MCPServerItem({
  server,
  isSelected,
  isExpanded,
  onToggleExpand,
  onAdd,
  onRemove,
}: MCPServerItemProps) {
  // Fetch tools for this server when expanded
  const { data: tools = [], isLoading: isLoadingTools } = useQuery({
    queryKey: ['mcp-tools', server._id],
    queryFn: () => apiClient.getMCPServerTools(server._id),
    enabled: isExpanded,
  })

  return (
    <div className="border rounded-lg overflow-hidden">
      <div
        className={`flex items-center justify-between p-3 cursor-pointer hover:bg-muted/50 transition-colors ${
          isSelected ? 'bg-primary/5 border-primary/20' : ''
        }`}
        onClick={onToggleExpand}
      >
        <div className="flex items-center gap-3">
          <Server className="h-4 w-4 text-muted-foreground" />
          <div>
            <p className="font-medium text-sm">{server.name}</p>
            <p className="text-xs text-muted-foreground">{server.description}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {isSelected ? (
            <Badge variant="default" className="text-xs">Added</Badge>
          ) : (
            <Button
              variant="outline"
              size="sm"
              onClick={(e) => {
                e.stopPropagation()
                onAdd()
              }}
            >
              <Plus className="h-3 w-3 mr-1" />
              Add
            </Button>
          )}
          {isExpanded ? (
            <ChevronUp className="h-4 w-4 text-muted-foreground" />
          ) : (
            <ChevronDown className="h-4 w-4 text-muted-foreground" />
          )}
        </div>
      </div>

      {isExpanded && (
        <div className="border-t bg-muted/20 p-3">
          {isLoadingTools ? (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading tools...
            </div>
          ) : tools.length === 0 ? (
            <p className="text-sm text-muted-foreground">No tools found on this server</p>
          ) : (
            <div className="space-y-3">
              <p className="text-xs font-medium text-muted-foreground uppercase">
                Available Tools ({tools.length})
              </p>
              <div className="grid gap-2">
                {tools.map((tool) => (
                  <div
                    key={tool.name}
                    className="text-sm p-2 border rounded bg-background"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <p className="font-medium font-mono text-xs">{tool.name}</p>
                        <p className="text-xs text-muted-foreground mt-1">
                          {tool.description}
                        </p>
                      </div>
                    </div>
                    {Object.keys(tool.parameters).length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1">
                        {Object.entries(tool.parameters).map(([name, param]) => (
                          <Badge
                            key={name}
                            variant={param.required ? 'default' : 'secondary'}
                            className="text-xs font-mono"
                          >
                            {name}
                            {param.required && '*'}
                          </Badge>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
              {isSelected && (
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full"
                  onClick={(e) => {
                    e.stopPropagation()
                    onRemove()
                  }}
                >
                  <X className="h-3 w-3 mr-1" />
                  Remove from Agent
                </Button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
