/**
 * Agent Node Configuration Component
 *
 * Allows users to configure an Agent node:
 * - Select which agent to use
 * - Set timeout
 * - Configure output variables
 */

import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Bot, Loader2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card } from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { apiClient } from '@/lib/api'
import type { Agent } from '@/types'

interface AgentNodeConfigProps {
  nodeId: string
  data: any
  onChange: (nodeId: string, data: any) => void
}

export function AgentNodeConfig({ nodeId, data, onChange }: AgentNodeConfigProps) {
  const [selectedAgentId, setSelectedAgentId] = useState(data.agentId || '')
  const [timeout, setTimeout] = useState(data.timeout || 30)
  const [outputVariable, setOutputVariable] = useState(data.outputVariable || '')

  const { data: agents = [], isLoading } = useQuery({
    queryKey: ['agents'],
    queryFn: () => apiClient.getAgents(),
  })

  const handleSave = () => {
    onChange(nodeId, {
      ...data,
      agentId: selectedAgentId,
      timeout,
      outputVariable,
    })
  }

  const selectedAgent = agents.find((a) => a._id === selectedAgentId)

  return (
    <Card className="p-4 space-y-4">
      <div className="flex items-center gap-2 mb-4">
        <Bot className="h-5 w-5 text-blue-600" />
        <h3 className="font-semibold">Agent Configuration</h3>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-4">
          <Loader2 className="h-5 w-5 animate-spin" />
        </div>
      ) : (
        <>
          <div className="space-y-2">
            <Label>Select Agent</Label>
            <Select value={selectedAgentId} onValueChange={setSelectedAgentId}>
              <SelectTrigger>
                <SelectValue placeholder="Choose an agent..." />
              </SelectTrigger>
              <SelectContent>
                {agents.map((agent) => (
                  <SelectItem key={agent._id} value={agent._id}>
                    {agent.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {selectedAgent && (
              <p className="text-xs text-muted-foreground">
                {selectedAgent.description || 'No description'}
              </p>
            )}
          </div>

          <div className="space-y-2">
            <Label>Timeout (seconds)</Label>
            <Input
              type="number"
              min="5"
              max="300"
              value={timeout}
              onChange={(e) => setTimeout(Number(e.target.value))}
            />
            <p className="text-xs text-muted-foreground">
              Maximum execution time for this agent
            </p>
          </div>

          <div className="space-y-2">
            <Label>Output Variable (optional)</Label>
            <Input
              placeholder="e.g., context.agent_response"
              value={outputVariable}
              onChange={(e) => setOutputVariable(e.target.value)}
            />
            <p className="text-xs text-muted-foreground">
              Store agent output in this variable for later use
            </p>
          </div>

          <Button onClick={handleSave} className="w-full">
            Save Configuration
          </Button>
        </>
      )}
    </Card>
  )
}
