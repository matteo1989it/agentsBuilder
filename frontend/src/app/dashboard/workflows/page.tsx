'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Workflow, Plus, Loader2, Edit, Trash2, Copy, CheckCircle, XCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { apiClient } from '@/lib/api'
import type { WorkflowListItem } from '@/types'

export default function WorkflowsPage() {
  const queryClient = useQueryClient()

  // Fetch workflows
  const { data: workflows = [], isLoading, error } = useQuery({
    queryKey: ['workflows'],
    queryFn: () => apiClient.getWorkflows(),
  })

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiClient.deleteWorkflow(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
    },
  })

  // Duplicate mutation
  const duplicateMutation = useMutation({
    mutationFn: (id: string) => apiClient.duplicateWorkflow(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
    },
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin mx-auto text-primary" />
          <p className="text-muted-foreground">Loading workflows...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Card>
          <CardContent className="p-6">
            <p className="text-destructive">Failed to load workflows. Please try again.</p>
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

      {/* Workflows Grid or Empty State */}
      {workflows.length === 0 ? (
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
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {workflows.map((workflow) => (
            <WorkflowCard
              key={workflow._id}
              workflow={workflow}
              onDelete={(id) => deleteMutation.mutate(id)}
              onDuplicate={(id) => duplicateMutation.mutate(id)}
            />
          ))}
        </div>
      )}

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

function WorkflowCard({
  workflow,
  onDelete,
  onDuplicate,
}: {
  workflow: WorkflowListItem
  onDelete: (id: string) => void
  onDuplicate: (id: string) => void
}) {
  const [isDeleting, setIsDeleting] = useState(false)
  const [isDuplicating, setIsDuplicating] = useState(false)

  const handleDelete = async () => {
    if (!confirm(`Are you sure you want to delete "${workflow.name}"?`)) {
      return
    }

    setIsDeleting(true)
    try {
      await onDelete(workflow._id)
    } catch (error) {
      console.error('Failed to delete workflow:', error)
      alert('Failed to delete workflow')
    } finally {
      setIsDeleting(false)
    }
  }

  const handleDuplicate = async () => {
    setIsDuplicating(true)
    try {
      await onDuplicate(workflow._id)
    } catch (error) {
      console.error('Failed to duplicate workflow:', error)
      alert('Failed to duplicate workflow')
    } finally {
      setIsDuplicating(false)
    }
  }

  return (
    <Card className="hover:shadow-md transition-shadow">
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-lg mb-2">{workflow.name}</CardTitle>
            <div className="flex gap-2 flex-wrap mb-2">
              <Badge variant={workflow.enabled ? 'default' : 'secondary'} className="text-xs">
                {workflow.enabled ? (
                  <>
                    <CheckCircle className="h-3 w-3 mr-1" />
                    Enabled
                  </>
                ) : (
                  <>
                    <XCircle className="h-3 w-3 mr-1" />
                    Disabled
                  </>
                )}
              </Badge>
              <Badge variant="outline" className="text-xs">
                {workflow.node_count} nodes
              </Badge>
            </div>
          </div>
        </div>
        {workflow.description && (
          <CardDescription className="line-clamp-2">
            {workflow.description}
          </CardDescription>
        )}
      </CardHeader>
      <CardContent>
        <div className="text-xs text-muted-foreground mb-4">
          Updated: {new Date(workflow.updated_at).toLocaleDateString()}
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href={`/dashboard/workflows/builder?id=${workflow._id}`}>
            <Button variant="outline" size="sm">
              <Edit className="h-3 w-3 mr-2" />
              Edit
            </Button>
          </Link>
          <Button
            variant="outline"
            size="sm"
            onClick={handleDuplicate}
            disabled={isDuplicating}
          >
            {isDuplicating ? (
              <Loader2 className="h-3 w-3 animate-spin" />
            ) : (
              <Copy className="h-3 w-3" />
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
