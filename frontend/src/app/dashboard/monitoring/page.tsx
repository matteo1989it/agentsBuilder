'use client'

/**
 * Monitoring Dashboard
 *
 * Displays workflow execution metrics, logs, and analytics.
 */

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  Activity,
  CheckCircle2,
  XCircle,
  Clock,
  TrendingUp,
  AlertTriangle,
  RefreshCw,
  Loader2,
  BarChart3,
  Workflow,
  Zap,
} from 'lucide-react'
import type { ExecutionStats, WorkflowStats, RecentExecution, ErrorLog, ExecutionTrend, NodeTypeStats } from '@/types'

function formatDuration(ms: number): string {
  if (ms < 1000) return `${ms}ms`
  if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`
  return `${(ms / 60000).toFixed(1)}m`
}

function formatDate(dateString: string): string {
  const date = new Date(dateString)
  return date.toLocaleString()
}

function StatsCards({ stats }: { stats: ExecutionStats }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Total Executions</CardTitle>
          <Activity className="h-4 w-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{stats.total_executions}</div>
          <p className="text-xs text-muted-foreground">
            {stats.executions_today} today, {stats.executions_this_week} this week
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Success Rate</CardTitle>
          <TrendingUp className="h-4 w-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{stats.success_rate.toFixed(1)}%</div>
          <p className="text-xs text-muted-foreground">
            {stats.successful_executions} successful, {stats.failed_executions} failed
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Avg Duration</CardTitle>
          <Clock className="h-4 w-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{formatDuration(stats.avg_duration_ms)}</div>
          <p className="text-xs text-muted-foreground">
            Average execution time
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Workflows</CardTitle>
          <Workflow className="h-4 w-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{stats.total_workflows}</div>
          <p className="text-xs text-muted-foreground">
            {stats.active_workflows} active
          </p>
        </CardContent>
      </Card>
    </div>
  )
}

function WorkflowStatsTable({ workflows }: { workflows: WorkflowStats[] }) {
  if (workflows.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        No workflow statistics available yet
      </div>
    )
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Workflow</TableHead>
          <TableHead className="text-center">Executions</TableHead>
          <TableHead className="text-center">Success Rate</TableHead>
          <TableHead className="text-center">Avg Duration</TableHead>
          <TableHead className="text-right">Last Execution</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {workflows.map((wf) => (
          <TableRow key={wf.workflow_id}>
            <TableCell className="font-medium">{wf.workflow_name}</TableCell>
            <TableCell className="text-center">
              <div className="flex items-center justify-center gap-2">
                <span>{wf.total_executions}</span>
                <span className="text-xs text-muted-foreground">
                  ({wf.successful_executions}/{wf.failed_executions})
                </span>
              </div>
            </TableCell>
            <TableCell className="text-center">
              <Badge variant={wf.success_rate >= 90 ? 'default' : wf.success_rate >= 70 ? 'secondary' : 'destructive'}>
                {wf.success_rate.toFixed(1)}%
              </Badge>
            </TableCell>
            <TableCell className="text-center">{formatDuration(wf.avg_duration_ms)}</TableCell>
            <TableCell className="text-right text-sm text-muted-foreground">
              {wf.last_execution ? formatDate(wf.last_execution) : 'Never'}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}

function RecentExecutionsTable({ executions, statusFilter, onStatusFilterChange }: {
  executions: RecentExecution[]
  statusFilter: string
  onStatusFilterChange: (value: string) => void
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div className="text-sm text-muted-foreground">
          Showing {executions.length} recent executions
        </div>
        <Select value={statusFilter} onValueChange={onStatusFilterChange}>
          <SelectTrigger className="w-[150px]">
            <SelectValue placeholder="Filter by status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Status</SelectItem>
            <SelectItem value="completed">Completed</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {executions.length === 0 ? (
        <div className="text-center py-8 text-muted-foreground">
          No executions found
        </div>
      ) : (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Workflow</TableHead>
              <TableHead className="text-center">Status</TableHead>
              <TableHead className="text-center">Steps</TableHead>
              <TableHead className="text-center">Duration</TableHead>
              <TableHead className="text-right">Time</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {executions.map((exec) => (
              <TableRow key={exec.execution_id}>
                <TableCell>
                  <div>
                    <div className="font-medium">{exec.workflow_name}</div>
                    <div className="text-xs text-muted-foreground font-mono">
                      {exec.execution_id.substring(0, 8)}...
                    </div>
                  </div>
                </TableCell>
                <TableCell className="text-center">
                  {exec.status === 'completed' ? (
                    <Badge variant="default" className="bg-green-500">
                      <CheckCircle2 className="h-3 w-3 mr-1" />
                      Completed
                    </Badge>
                  ) : (
                    <Badge variant="destructive">
                      <XCircle className="h-3 w-3 mr-1" />
                      Failed
                    </Badge>
                  )}
                </TableCell>
                <TableCell className="text-center">{exec.steps_count}</TableCell>
                <TableCell className="text-center">{formatDuration(exec.duration_ms)}</TableCell>
                <TableCell className="text-right text-sm text-muted-foreground">
                  {formatDate(exec.started_at)}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </div>
  )
}

function ErrorLogsTable({ errors }: { errors: ErrorLog[] }) {
  if (errors.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        <CheckCircle2 className="h-12 w-12 mx-auto mb-4 text-green-500" />
        <p>No errors recorded</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {errors.map((error, idx) => (
        <Card key={`${error.execution_id}-${idx}`} className="border-red-200 bg-red-50/50">
          <CardContent className="pt-4">
            <div className="flex items-start gap-3">
              <AlertTriangle className="h-5 w-5 text-red-500 mt-0.5" />
              <div className="flex-1 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-medium">{error.workflow_name}</span>
                  <span className="text-xs text-muted-foreground">
                    {formatDate(error.timestamp)}
                  </span>
                </div>
                {error.node_type && (
                  <div className="text-xs text-muted-foreground">
                    Node: <Badge variant="outline" className="ml-1">{error.node_type}</Badge>
                  </div>
                )}
                <pre className="text-sm text-red-700 bg-red-100 p-2 rounded mt-2 overflow-x-auto">
                  {error.error_message}
                </pre>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

function ExecutionTrendsChart({ trends }: { trends: ExecutionTrend[] }) {
  if (trends.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        No trend data available
      </div>
    )
  }

  const maxTotal = Math.max(...trends.map(t => t.total), 1)

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-4 text-sm">
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-green-500" />
          <span>Successful</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded bg-red-500" />
          <span>Failed</span>
        </div>
      </div>

      <div className="space-y-2">
        {trends.map((trend) => (
          <div key={trend.date} className="flex items-center gap-4">
            <div className="w-20 text-sm text-muted-foreground">
              {new Date(trend.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
            </div>
            <div className="flex-1 h-8 bg-muted rounded-lg overflow-hidden flex">
              <div
                className="h-full bg-green-500 transition-all"
                style={{ width: `${(trend.successful / maxTotal) * 100}%` }}
              />
              <div
                className="h-full bg-red-500 transition-all"
                style={{ width: `${(trend.failed / maxTotal) * 100}%` }}
              />
            </div>
            <div className="w-16 text-sm text-right">
              {trend.total}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function NodeStatsTable({ nodeStats }: { nodeStats: NodeTypeStats[] }) {
  if (nodeStats.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        No node statistics available
      </div>
    )
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Node Type</TableHead>
          <TableHead className="text-center">Total Runs</TableHead>
          <TableHead className="text-center">Success / Failed</TableHead>
          <TableHead className="text-right">Avg Duration</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {nodeStats.map((ns) => (
          <TableRow key={ns.node_type}>
            <TableCell>
              <Badge variant="outline">{ns.node_type}</Badge>
            </TableCell>
            <TableCell className="text-center">{ns.total_executions}</TableCell>
            <TableCell className="text-center">
              <span className="text-green-600">{ns.successful}</span>
              {' / '}
              <span className="text-red-600">{ns.failed}</span>
            </TableCell>
            <TableCell className="text-right">{formatDuration(ns.avg_duration_ms)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}

export default function MonitoringPage() {
  const [statusFilter, setStatusFilter] = useState('all')
  const [trendDays, setTrendDays] = useState(7)

  const {
    data: stats,
    isLoading: statsLoading,
    refetch: refetchStats,
  } = useQuery({
    queryKey: ['monitoring-stats'],
    queryFn: () => apiClient.getExecutionStats(),
  })

  const { data: workflowStats, isLoading: workflowStatsLoading } = useQuery({
    queryKey: ['monitoring-workflows'],
    queryFn: () => apiClient.getWorkflowStats(10),
  })

  const { data: recentExecutions, isLoading: executionsLoading } = useQuery({
    queryKey: ['monitoring-executions', statusFilter],
    queryFn: () => apiClient.getRecentExecutions(50, statusFilter === 'all' ? undefined : statusFilter),
  })

  const { data: errorLogs, isLoading: errorsLoading } = useQuery({
    queryKey: ['monitoring-errors'],
    queryFn: () => apiClient.getErrorLogs(20),
  })

  const { data: trends, isLoading: trendsLoading } = useQuery({
    queryKey: ['monitoring-trends', trendDays],
    queryFn: () => apiClient.getExecutionTrends(trendDays),
  })

  const { data: nodeStats, isLoading: nodeStatsLoading } = useQuery({
    queryKey: ['monitoring-node-stats'],
    queryFn: () => apiClient.getNodeTypeStats(),
  })

  const isLoading = statsLoading || workflowStatsLoading || executionsLoading || errorsLoading || trendsLoading || nodeStatsLoading

  const handleRefresh = () => {
    refetchStats()
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Monitoring</h1>
          <p className="text-muted-foreground">
            Track workflow execution metrics, logs, and performance
          </p>
        </div>
        <Button onClick={handleRefresh} variant="outline" disabled={isLoading}>
          {isLoading ? (
            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4 mr-2" />
          )}
          Refresh
        </Button>
      </div>

      {/* Stats Cards */}
      {statsLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i}>
              <CardHeader className="pb-2">
                <div className="h-4 w-24 bg-muted animate-pulse rounded" />
              </CardHeader>
              <CardContent>
                <div className="h-8 w-16 bg-muted animate-pulse rounded" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : stats ? (
        <StatsCards stats={stats} />
      ) : null}

      {/* Main Content Tabs */}
      <Tabs defaultValue="executions" className="space-y-4">
        <TabsList>
          <TabsTrigger value="executions" className="flex items-center gap-2">
            <Zap className="h-4 w-4" />
            Recent Executions
          </TabsTrigger>
          <TabsTrigger value="workflows" className="flex items-center gap-2">
            <Workflow className="h-4 w-4" />
            Workflow Stats
          </TabsTrigger>
          <TabsTrigger value="errors" className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4" />
            Errors
            {errorLogs && errorLogs.length > 0 && (
              <Badge variant="destructive" className="ml-1">{errorLogs.length}</Badge>
            )}
          </TabsTrigger>
          <TabsTrigger value="trends" className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4" />
            Trends
          </TabsTrigger>
          <TabsTrigger value="nodes" className="flex items-center gap-2">
            <Activity className="h-4 w-4" />
            Node Stats
          </TabsTrigger>
        </TabsList>

        <TabsContent value="executions">
          <Card>
            <CardHeader>
              <CardTitle>Recent Executions</CardTitle>
              <CardDescription>
                Latest workflow execution history
              </CardDescription>
            </CardHeader>
            <CardContent>
              {executionsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
              ) : recentExecutions ? (
                <RecentExecutionsTable
                  executions={recentExecutions}
                  statusFilter={statusFilter}
                  onStatusFilterChange={setStatusFilter}
                />
              ) : null}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="workflows">
          <Card>
            <CardHeader>
              <CardTitle>Workflow Statistics</CardTitle>
              <CardDescription>
                Performance metrics by workflow
              </CardDescription>
            </CardHeader>
            <CardContent>
              {workflowStatsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
              ) : workflowStats ? (
                <WorkflowStatsTable workflows={workflowStats} />
              ) : null}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="errors">
          <Card>
            <CardHeader>
              <CardTitle>Error Logs</CardTitle>
              <CardDescription>
                Recent workflow execution errors
              </CardDescription>
            </CardHeader>
            <CardContent>
              {errorsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
              ) : errorLogs ? (
                <ErrorLogsTable errors={errorLogs} />
              ) : null}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="trends">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>Execution Trends</CardTitle>
                  <CardDescription>
                    Daily execution counts over time
                  </CardDescription>
                </div>
                <Select value={String(trendDays)} onValueChange={(v) => setTrendDays(Number(v))}>
                  <SelectTrigger className="w-[150px]">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="7">Last 7 days</SelectItem>
                    <SelectItem value="14">Last 14 days</SelectItem>
                    <SelectItem value="30">Last 30 days</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardHeader>
            <CardContent>
              {trendsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
              ) : trends ? (
                <ExecutionTrendsChart trends={trends} />
              ) : null}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="nodes">
          <Card>
            <CardHeader>
              <CardTitle>Node Type Statistics</CardTitle>
              <CardDescription>
                Performance metrics by node type
              </CardDescription>
            </CardHeader>
            <CardContent>
              {nodeStatsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
                </div>
              ) : nodeStats ? (
                <NodeStatsTable nodeStats={nodeStats} />
              ) : null}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
