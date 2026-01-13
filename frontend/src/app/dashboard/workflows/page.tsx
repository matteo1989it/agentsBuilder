'use client'

import Link from 'next/link'
import { Workflow, Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function WorkflowsPage() {
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Workflows</h1>
          <p className="text-muted-foreground mt-2">
            Build and manage multi-agent workflows
          </p>
        </div>
        <Link href="/dashboard/workflows/builder">
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Create Workflow
          </Button>
        </Link>
      </div>

      {/* Empty State */}
      <Card>
        <CardContent className="flex flex-col items-center justify-center py-16">
          <Workflow className="h-12 w-12 text-muted-foreground mb-4" />
          <h3 className="text-lg font-semibold mb-2">No workflows yet</h3>
          <p className="text-sm text-muted-foreground mb-6 text-center max-w-md">
            Create your first workflow to orchestrate multiple agents with conditional
            logic, loops, and external tool integrations.
          </p>
          <Link href="/dashboard/workflows/builder">
            <Button>
              <Plus className="h-4 w-4 mr-2" />
              Create Your First Workflow
            </Button>
          </Link>
        </CardContent>
      </Card>

      {/* Info Card */}
      <Card>
        <CardHeader>
          <CardTitle>About Workflows</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Workflows allow you to create complex multi-agent systems with:
          </p>
          <ul className="text-sm text-muted-foreground space-y-2 list-disc list-inside">
            <li>Multiple AI agents working together</li>
            <li>Conditional branching (if/else logic)</li>
            <li>Loops (while conditions)</li>
            <li>Safety guardrails</li>
            <li>External tool integrations via MCP</li>
            <li>Document search and RAG</li>
            <li>Data transformations</li>
            <li>Human-in-the-loop approvals</li>
          </ul>
        </CardContent>
      </Card>
    </div>
  )
}
