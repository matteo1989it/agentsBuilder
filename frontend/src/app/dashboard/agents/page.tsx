'use client'

import { useState } from 'react'
import Link from 'next/link'
import { Plus, Search, MoreVertical, Pencil, Trash2, Bot } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import type { Agent } from '@/types'

// Mock data for demonstration
const mockAgents: Agent[] = []

export default function AgentsPage() {
  const [searchQuery, setSearchQuery] = useState('')
  const agents = mockAgents

  const filteredAgents = agents.filter((agent) =>
    agent.name.toLowerCase().includes(searchQuery.toLowerCase())
  )

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Agents</h1>
          <p className="text-muted-foreground mt-2">
            Manage your AI agents
          </p>
        </div>
        <Link href="/dashboard/agents/new">
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Create Agent
          </Button>
        </Link>
      </div>

      {/* Search */}
      <div className="flex items-center gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search agents..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
          />
        </div>
      </div>

      {/* Agents Grid */}
      {filteredAgents.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Bot className="h-12 w-12 text-muted-foreground mb-4" />
            <h3 className="text-lg font-semibold mb-2">No agents yet</h3>
            <p className="text-sm text-muted-foreground mb-6 text-center max-w-md">
              Create your first AI agent to get started. Agents can chat with
              users, access documents, and call external tools.
            </p>
            <Link href="/dashboard/agents/new">
              <Button>
                <Plus className="h-4 w-4 mr-2" />
                Create Your First Agent
              </Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredAgents.map((agent) => (
            <AgentCard key={agent._id} agent={agent} />
          ))}
        </div>
      )}
    </div>
  )
}

function AgentCard({ agent }: { agent: Agent }) {
  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader className="flex flex-row items-start justify-between space-y-0">
        <div className="flex-1">
          <CardTitle className="text-lg mb-2">{agent.name}</CardTitle>
          <div className="flex gap-2 flex-wrap">
            <Badge variant="secondary" className="text-xs">
              {agent.type}
            </Badge>
            <Badge variant="outline" className="text-xs">
              {agent.model_config.provider}
            </Badge>
            {agent.tools.length > 0 && (
              <Badge variant="outline" className="text-xs">
                {agent.tools.length} tools
              </Badge>
            )}
          </div>
        </div>
        <button className="text-muted-foreground hover:text-foreground">
          <MoreVertical className="h-4 w-4" />
        </button>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-muted-foreground line-clamp-2 mb-4">
          {agent.system_prompt_template.substring(0, 100)}...
        </p>
        <div className="flex gap-2">
          <Link href={`/dashboard/agents/${agent._id}`} className="flex-1">
            <Button variant="outline" size="sm" className="w-full">
              <Pencil className="h-3 w-3 mr-2" />
              Edit
            </Button>
          </Link>
          <Button variant="outline" size="sm">
            <Trash2 className="h-3 w-3" />
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
