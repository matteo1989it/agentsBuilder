'use client'

import { useState, useMemo } from 'react'
import Link from 'next/link'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  Workflow,
  Plus,
  Loader2,
  Edit,
  Trash2,
  Copy,
  CheckCircle,
  XCircle,
  Play,
  Clock,
  Search,
  Filter,
  BarChart3,
  TrendingUp,
  AlertCircle,
  MoreHorizontal,
  Zap,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import { Progress } from '@/components/ui/progress'
import { cn } from '@/lib/utils'
import { apiClient } from '@/lib/api'
import type { WorkflowListItem, WorkflowStats } from '@/types'

type FilterStatus = 'all' | 'enabled' | 'disabled'

export default function WorkflowsPage() {
  const [searchQuery, setSearchQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<FilterStatus>('all')
  const [runDialogOpen, setRunDialogOpen] = useState(false)
  const [selectedWorkflowId, setSelectedWorkflowId] = useState<string | null>(null)
  const [runMessage, setRunMessage] = useState('')
  const queryClient = useQueryClient()

  // Fetch workflows
  const { data: workflows = [], isLoading } = useQuery({
    queryKey: ['workflows'],
    queryFn: () => apiClient.getWorkflows(),
  })

  // Fetch workflow stats
  const { data: workflowStats = [] } = useQuery({
    queryKey: ['workflow-stats'],
    queryFn: () => apiClient.getWorkflowStats(100),
  })

  // Create stats map for quick lookup
  const statsMap = useMemo(() => {
    const map = new Map<string, WorkflowStats>()
    workflowStats.forEach((stat) => {
      map.set(stat.workflow_id, stat)
    })
    return map
  }, [workflowStats])

  // Filter workflows
  const filteredWorkflows = useMemo(() => {
    return workflows.filter((wf) => {
      // Search filter
      if (searchQuery) {
        const query = searchQuery.toLowerCase()
        if (
          !wf.name.toLowerCase().includes(query) &&
          !wf.description?.toLowerCase().includes(query)
        ) {
          return false
        }
      }

      // Status filter
      if (statusFilter === 'enabled' && !wf.enabled) return false
      if (statusFilter === 'disabled' && wf.enabled) return false

      return true
    })
  }, [workflows, searchQuery, statusFilter])

  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiClient.deleteWorkflow(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
      queryClient.invalidateQueries({ queryKey: ['workflow-stats'] })
    },
  })

  // Duplicate mutation
  const duplicateMutation = useMutation({
    mutationFn: (id: string) => apiClient.duplicateWorkflow(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
    },
  })

  // Execute workflow mutation
  const executeMutation = useMutation({
    mutationFn: ({ workflowId, message }: { workflowId: string; message: string }) =>
      apiClient.executeWorkflow(workflowId, { message }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflow-stats'] })
      setRunDialogOpen(false)
      setRunMessage('')
      setSelectedWorkflowId(null)
    },
  })

  const handleRunWorkflow = (workflowId: string) => {
    setSelectedWorkflowId(workflowId)
    setRunDialogOpen(true)
  }

  const handleExecute = () => {
    if (!selectedWorkflowId || !runMessage.trim()) return
    executeMutation.mutate({
      workflowId: selectedWorkflowId,
      message: runMessage.trim(),
    })
  }

  const selectedWorkflow = workflows.find((wf) => wf._id === selectedWorkflowId)

  // Calculate totals for header stats
  const totalExecutions = workflowStats.reduce((sum, s) => sum + s.total_executions, 0)
  const totalSuccessful = workflowStats.reduce((sum, s) => sum + s.successful_executions, 0)
  const overallSuccessRate = totalExecutions > 0 ? (totalSuccessful / totalExecutions) * 100 : 0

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

      {/* Stats Cards */}
      {workflows.length > 0 && (
        <div className="grid gap-4 md:grid-cols-4">
          <Card>
            <CardContent className="pt-4">
              <div className="flex items-center gap-2">
                <Workflow className="h-4 w-4 text-muted-foreground" />
                <span className="text-sm text-muted-foreground">Total Workflows</span>
              </div>
              <p className="text-2xl font-bold mt-1">{workflows.length}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <div className="flex items-center gap-2">
                <CheckCircle className="h-4 w-4 text-green-500" />
                <span className="text-sm text-muted-foreground">Active</span>
              </div>
              <p className="text-2xl font-bold mt-1">
                {workflows.filter((w) => w.enabled).length}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <div className="flex items-center gap-2">
                <Zap className="h-4 w-4 text-blue-500" />
                <span className="text-sm text-muted-foreground">Total Executions</span>
              </div>
              <p className="text-2xl font-bold mt-1">{totalExecutions}</p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="pt-4">
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-green-500" />
                <span className="text-sm text-muted-foreground">Success Rate</span>
              </div>
              <p className="text-2xl font-bold mt-1">{overallSuccessRate.toFixed(1)}%</p>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Search and Filters */}
      {workflows.length > 0 && (
        <div className="flex items-center gap-4">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search workflows..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>
          <Select
            value={statusFilter}
            onValueChange={(v) => setStatusFilter(v as FilterStatus)}
          >
            <SelectTrigger className="w-[150px]">
              <Filter className="h-4 w-4 mr-2" />
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Status</SelectItem>
              <SelectItem value="enabled">Enabled</SelectItem>
              <SelectItem value="disabled">Disabled</SelectItem>
            </SelectContent>
          </Select>
          <span className="text-sm text-muted-foreground">
            {filteredWorkflows.length} of {workflows.length} workflows
          </span>
        </div>
      )}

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
      ) : filteredWorkflows.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-16">
            <Search className="h-12 w-12 text-muted-foreground mb-4" />
            <h3 className="text-lg font-semibold mb-2">No matching workflows</h3>
            <p className="text-sm text-muted-foreground">
              Try adjusting your search or filters
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredWorkflows.map((workflow) => (
            <WorkflowCard
              key={workflow._id}
              workflow={workflow}
              stats={statsMap.get(workflow._id)}
              onDelete={(id) => deleteMutation.mutate(id)}
              onDuplicate={(id) => duplicateMutation.mutate(id)}
              onRun={(id) => handleRunWorkflow(id)}
            />
          ))}
        </div>
      )}

      {/* Run Workflow Dialog */}
      <Dialog open={runDialogOpen} onOpenChange={setRunDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Run Workflow</DialogTitle>
            <DialogDescription>
              Execute "{selectedWorkflow?.name}" with an input message
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Input Message</Label>
              <Textarea
                placeholder="Enter your message to start the workflow..."
                value={runMessage}
                onChange={(e) => setRunMessage(e.target.value)}
                rows={4}
              />
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setRunDialogOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={handleExecute}
              disabled={!runMessage.trim() || executeMutation.isPending}
            >
              {executeMutation.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Running...
                </>
              ) : (
                <>
                  <Play className="h-4 w-4 mr-2" />
                  Run
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function WorkflowCard({
  workflow,
  stats,
  onDelete,
  onDuplicate,
  onRun,
}: {
  workflow: WorkflowListItem
  stats?: WorkflowStats
  onDelete: (id: string) => void
  onDuplicate: (id: string) => void
  onRun: (id: string) => void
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
    } finally {
      setIsDuplicating(false)
    }
  }

  const successRate = stats?.success_rate ?? 0
  const hasExecutions = (stats?.total_executions ?? 0) > 0

  return (
    <Card className="group hover:shadow-md transition-all hover:border-primary/50">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <CardTitle className="text-lg truncate">{workflow.name}</CardTitle>
            </div>
            <div className="flex gap-2 flex-wrap">
              <Badge
                variant={workflow.enabled ? 'default' : 'secondary'}
                className="text-xs"
              >
                {workflow.enabled ? (
                  <>
                    <CheckCircle className="h-3 w-3 mr-1" />
                    Active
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
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                className="h-8 w-8 opacity-0 group-hover:opacity-100 transition-opacity"
              >
                <MoreHorizontal className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => onRun(workflow._id)}>
                <Play className="h-4 w-4 mr-2" />
                Run
              </DropdownMenuItem>
              <DropdownMenuItem asChild>
                <Link href={`/dashboard/workflows/builder?id=${workflow._id}`}>
                  <Edit className="h-4 w-4 mr-2" />
                  Edit
                </Link>
              </DropdownMenuItem>
              <DropdownMenuItem onClick={handleDuplicate} disabled={isDuplicating}>
                <Copy className="h-4 w-4 mr-2" />
                Duplicate
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem
                onClick={handleDelete}
                disabled={isDeleting}
                className="text-destructive"
              >
                <Trash2 className="h-4 w-4 mr-2" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
        {workflow.description && (
          <CardDescription className="line-clamp-2 mt-2">
            {workflow.description}
          </CardDescription>
        )}
      </CardHeader>
      <CardContent className="pt-0">
        {/* Execution Stats */}
        {hasExecutions ? (
          <div className="space-y-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">Success Rate</span>
              <span
                className={cn(
                  'font-medium',
                  successRate >= 80
                    ? 'text-green-600'
                    : successRate >= 50
                    ? 'text-yellow-600'
                    : 'text-red-600'
                )}
              >
                {successRate.toFixed(0)}%
              </span>
            </div>
            <Progress
              value={successRate}
              className={cn(
                'h-1.5',
                successRate >= 80
                  ? '[&>div]:bg-green-500'
                  : successRate >= 50
                  ? '[&>div]:bg-yellow-500'
                  : '[&>div]:bg-red-500'
              )}
            />
            <div className="flex items-center justify-between text-xs text-muted-foreground">
              <div className="flex items-center gap-1">
                <BarChart3 className="h-3 w-3" />
                {stats?.total_executions} runs
              </div>
              {stats?.last_execution && (
                <div className="flex items-center gap-1">
                  <Clock className="h-3 w-3" />
                  {new Date(stats.last_execution).toLocaleDateString()}
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="flex items-center gap-2 text-sm text-muted-foreground py-2">
            <AlertCircle className="h-4 w-4" />
            No executions yet
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-2 mt-4 pt-4 border-t">
          <Button
            variant="default"
            size="sm"
            className="flex-1"
            onClick={() => onRun(workflow._id)}
            disabled={!workflow.enabled}
          >
            <Play className="h-3 w-3 mr-2" />
            Run
          </Button>
          <Link href={`/dashboard/workflows/builder?id=${workflow._id}`} className="flex-1">
            <Button variant="outline" size="sm" className="w-full">
              <Edit className="h-3 w-3 mr-2" />
              Edit
            </Button>
          </Link>
        </div>

        {/* Updated date */}
        <div className="text-xs text-muted-foreground mt-3 text-center">
          Updated {new Date(workflow.updated_at).toLocaleDateString()}
        </div>
      </CardContent>
    </Card>
  )
}
