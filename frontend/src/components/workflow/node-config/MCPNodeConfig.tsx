/**
 * MCP Node Configuration Component
 *
 * Allows users to configure MCP tool calls:
 * - Select MCP server
 * - Choose tool from server
 * - Configure tool parameters
 * - Set output variable
 */

import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Server, Loader2, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { apiClient } from '@/lib/api'
import type { MCPServer, MCPTool } from '@/types'

interface MCPNodeConfigProps {
  nodeId: string
  data: any
  onChange: (nodeId: string, data: any) => void
}

export function MCPNodeConfig({ nodeId, data, onChange }: MCPNodeConfigProps) {
  const [selectedServerId, setSelectedServerId] = useState(data.serverId || '')
  const [selectedToolName, setSelectedToolName] = useState(data.toolName || '')
  const [parameters, setParameters] = useState(data.parameters || {})
  const [outputVariable, setOutputVariable] = useState(data.outputVariable || '')

  // Fetch MCP servers
  const { data: servers = [], isLoading: serversLoading } = useQuery({
    queryKey: ['mcp-servers'],
    queryFn: () => apiClient.getMCPServers(),
  })

  // Fetch tools for selected server
  const { data: tools = [], isLoading: toolsLoading } = useQuery({
    queryKey: ['mcp-tools', selectedServerId],
    queryFn: () => apiClient.getMCPServerTools(selectedServerId, false),
    enabled: !!selectedServerId,
  })

  const selectedServer = servers.find((s) => s._id === selectedServerId)
  const selectedTool = tools.find((t) => t.name === selectedToolName)

  const handleParameterChange = (paramName: string, value: string) => {
    setParameters({
      ...parameters,
      [paramName]: value,
    })
  }

  const handleSave = () => {
    onChange(nodeId, {
      ...data,
      serverId: selectedServerId,
      toolName: selectedToolName,
      parameters,
      outputVariable,
    })
  }

  return (
    <Card className="p-4 space-y-4 max-h-[600px] overflow-y-auto">
      <div className="flex items-center gap-2 mb-4">
        <Server className="h-5 w-5 text-purple-500" />
        <h3 className="font-semibold">MCP Tool Configuration</h3>
      </div>

      {serversLoading ? (
        <div className="flex items-center justify-center py-4">
          <Loader2 className="h-5 w-5 animate-spin" />
        </div>
      ) : (
        <>
          {/* Server Selection */}
          <div className="space-y-2">
            <Label>MCP Server</Label>
            <Select value={selectedServerId} onValueChange={(value) => {
              setSelectedServerId(value)
              setSelectedToolName('')
              setParameters({})
            }}>
              <SelectTrigger>
                <SelectValue placeholder="Choose a server..." />
              </SelectTrigger>
              <SelectContent>
                {servers.filter((s) => s.enabled).map((server) => (
                  <SelectItem key={server._id} value={server._id}>
                    {server.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {selectedServer && (
              <p className="text-xs text-muted-foreground">
                {selectedServer.description}
              </p>
            )}
          </div>

          {/* Tool Selection */}
          {selectedServerId && (
            <div className="space-y-2">
              <Label>Tool</Label>
              {toolsLoading ? (
                <div className="flex items-center gap-2 py-2">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span className="text-sm text-muted-foreground">Loading tools...</span>
                </div>
              ) : tools.length === 0 ? (
                <div className="flex items-start gap-2 p-3 bg-muted rounded-md">
                  <AlertCircle className="h-4 w-4 text-muted-foreground mt-0.5" />
                  <p className="text-sm text-muted-foreground">No tools found on this server</p>
                </div>
              ) : (
                <>
                  <Select value={selectedToolName} onValueChange={setSelectedToolName}>
                    <SelectTrigger>
                      <SelectValue placeholder="Choose a tool..." />
                    </SelectTrigger>
                    <SelectContent>
                      {tools.map((tool) => (
                        <SelectItem key={tool.name} value={tool.name}>
                          {tool.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {selectedTool && (
                    <p className="text-xs text-muted-foreground">
                      {selectedTool.description}
                    </p>
                  )}
                </>
              )}
            </div>
          )}

          {/* Tool Parameters */}
          {selectedTool && Object.keys(selectedTool.parameters).length > 0 && (
            <div className="space-y-3 border-t pt-4">
              <Label className="text-base">Parameters</Label>
              {Object.entries(selectedTool.parameters).map(([paramName, param]) => (
                <div key={paramName} className="space-y-2">
                  <div className="flex items-center gap-2">
                    <Label className="text-sm font-mono">{paramName}</Label>
                    {param.required && (
                      <Badge variant="destructive" className="text-xs">
                        required
                      </Badge>
                    )}
                    <Badge variant="outline" className="text-xs">
                      {param.type}
                    </Badge>
                  </div>
                  <Input
                    placeholder={param.description || `Enter ${paramName}...`}
                    value={parameters[paramName] || ''}
                    onChange={(e) => handleParameterChange(paramName, e.target.value)}
                    className="font-mono text-sm"
                  />
                  <p className="text-xs text-muted-foreground">
                    {param.description}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    Use variables: {'{{'}{'{'}user.name{'}}'}{'}}'} or {'{{'}{'{'}context.data{'}}'}{'}'}
                  </p>
                </div>
              ))}
            </div>
          )}

          {/* Output Variable */}
          {selectedToolName && (
            <div className="space-y-2 border-t pt-4">
              <Label>Output Variable</Label>
              <Input
                placeholder="e.g., context.tool_result"
                value={outputVariable}
                onChange={(e) => setOutputVariable(e.target.value)}
                className="font-mono text-sm"
              />
              <p className="text-xs text-muted-foreground">
                Store tool output in this variable for later use in the workflow
              </p>
            </div>
          )}

          <Button
            onClick={handleSave}
            className="w-full"
            disabled={!selectedServerId || !selectedToolName}
          >
            Save Configuration
          </Button>
        </>
      )}
    </Card>
  )
}
