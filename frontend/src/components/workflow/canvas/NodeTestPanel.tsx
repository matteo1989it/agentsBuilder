'use client'

/**
 * Node Testing Panel - UI-only testing capability for advanced node controls
 *
 * Provides mock execution and logging for nodes without requiring backend connection.
 * Allows testing all node controls (execute, deactivate, delete, context menu, settings).
 */

import React, { useState, useCallback, useEffect, useRef } from 'react'
import { Card } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import { Separator } from '@/components/ui/separator'
import {
  Play,
  Loader2,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Pause,
  Trash2,
  Settings,
  MoreVertical,
  ChevronDown,
  ChevronRight,
  Clock,
  Terminal,
  Eye,
  EyeOff,
  Download,
  Zap,
  RotateCcw,
  SkipForward,
  Copy
} from 'lucide-react'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

interface CanvasNode {
  id: string
  type: string
  x: number
  y: number
  width: number
  height: number
  data: Record<string, any>
  inputs: any[]
  outputs: any[]
}

interface ExecutionLog {
  timestamp: string
  level: 'info' | 'success' | 'error' | 'warning'
  message: string
  details?: any
}

interface NodeTestPanelProps {
  node: CanvasNode | null
  onNodeDelete?: (nodeId: string) => void
  onNodeDeactivate?: (nodeId: string, deactivated: boolean) => void
  className?: string
}

export const NodeTestPanel: React.FC<NodeTestPanelProps> = ({
  node,
  onNodeDelete,
  onNodeDeactivate,
  className = ""
}) => {
  const [isExecuting, setIsExecuting] = useState(false)
  const [isDeactivated, setIsDeactivated] = useState(false)
  const [inputData, setInputData] = useState('')
  const [outputData, setOutputData] = useState<any>(null)
  const [executionLogs, setExecutionLogs] = useState<ExecutionLog[]>([])
  const [executionTime, setExecutionTime] = useState<number>(0)
  const [retryCount, setRetryCount] = useState(0)
  const [maxRetries, setMaxRetries] = useState(3)
  const [showLogs, setShowLogs] = useState(true)
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [selectedLogIndex, setSelectedLogIndex] = useState<number | null>(null)
  const logsEndRef = useRef<HTMLDivElement>(null)

  // Auto-scroll logs
  useEffect(() => {
    if (logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [executionLogs])

  // Add a log entry
  const addLog = useCallback((level: ExecutionLog['level'], message: string, details?: any) => {
    const log: ExecutionLog = {
      timestamp: new Date().toISOString(),
      level,
      message,
      details
    }
    setExecutionLogs(prev => [...prev, log])
  }, [])

  // Mock execution based on node type
  const mockExecute = useCallback(async (nodeType: string, data: any): Promise<{ output: any; duration: number }> => {
    // Simulate processing time (random between 100ms and 2s)
    const duration = Math.floor(Math.random() * 1900) + 100
    await new Promise(resolve => setTimeout(resolve, duration))

    // Generate mock output based on node type
    switch (nodeType) {
      case 'start_trigger':
        return {
          output: { trigger_fired: true, timestamp: new Date().toISOString() },
          duration
        }
      case 'webhook_trigger':
        return {
          output: { 
            trigger_data: { 
              event: 'webhook.received',
              payload: data || {}
            },
            timestamp: new Date().toISOString()
          },
          duration
        }
      case 'agent_action':
        return {
          output: {
            response: `Processed your request: ${data?.message || 'Hello!'}`,
            agent_id: data?.agent_id || 'mock-agent-1',
            tokens_used: Math.floor(Math.random() * 500) + 100
          },
          duration
        }
      case 'script_execution':
        const scriptType = node?.data?.script_type || 'bash'
        return {
          output: {
            stdout: `Script execution completed (${scriptType})`,
            stderr: '',
            exit_code: 0,
            input: data
          },
          duration
        }
      case 'content_generator':
        return {
          output: {
            content: `Generated content about: ${data?.topic || 'AI-generated content'}`,
            tone: data?.tone || 'neutral',
            word_count: Math.floor(Math.random() * 500) + 200
          },
          duration
        }
      case 'social_publisher':
        return {
          output: {
            status: 'published',
            platform: data?.platform || 'twitter',
            post_id: `post-${Date.now()}`,
            scheduled_for: data?.schedule_time || new Date().toISOString()
          },
          duration
        }
      case 'media_analyzer':
        return {
          output: {
            metrics: {
              views: Math.floor(Math.random() * 10000),
              likes: Math.floor(Math.random() * 500),
              shares: Math.floor(Math.random() * 100),
              engagement_rate: (Math.random() * 5 + 1).toFixed(2)
            },
            analysis_type: data?.analysis_type || 'performance'
          },
          duration
        }
      case 'workflow_orchestrator':
        return {
          output: {
            workflow: {
              nodes: [],
              edges: [],
              metadata: {
                generated: true,
                mode: data?.mode || 'ai'
              }
            }
          },
          duration
        }
      default:
        return {
          output: { data: data, processed_at: new Date().toISOString() },
          duration
        }
    }
  }, [node])

  // Execute node with mock data
  const handleExecute = useCallback(async (skipRetry = false) => {
    if (!node) return
    if (isDeactivated) {
      addLog('warning', 'Node is deactivated. Activate to execute.')
      return
    }

    setIsExecuting(true)
    setOutputData(null)
    
    const startTime = Date.now()
    const currentRetry = skipRetry ? 0 : retryCount
    
    addLog('info', `Starting execution (attempt ${currentRetry + 1})`, { node_type: node.type, node_id: node.id })

    try {
      // Parse input data
      let inputDataParsed: any = {}
      try {
        if (inputData.trim()) {
          inputDataParsed = JSON.parse(inputData)
        }
      } catch (e) {
        addLog('warning', 'Invalid JSON in input data. Using empty object.')
      }

      // Simulate validation
      addLog('info', 'Validating configuration...', node.data)
      await new Promise(resolve => setTimeout(resolve, 200))
      
      // Check execute once setting
      if (node.data.settings?.executeOnce && retryCount > 0 && !skipRetry) {
        addLog('info', 'Execute Once enabled - skipping duplicate execution')
        setIsExecuting(false)
        return
      }

      // Execute mock function
      const result = await mockExecute(node.type, inputDataParsed)
      
      const finalDuration = Date.now() - startTime
      setExecutionTime(finalDuration)
      setOutputData(result.output)
      
      addLog('success', `Execution completed successfully`, {
        duration_ms: finalDuration,
        output: result.output
      })

    } catch (error) {
      const finalDuration = Date.now() - startTime
      setExecutionTime(finalDuration)
      
      const errorMessage = error instanceof Error ? error.message : 'Unknown error'
      addLog('error', `Execution failed: ${errorMessage}`)

      // Retry logic
      if (!skipRetry && currentRetry < maxRetries && node.data.settings?.retryOnFail) {
        addLog('info', `Retrying... (${currentRetry + 1}/${maxRetries})`)
        setRetryCount(currentRetry + 1)
        await new Promise(resolve => setTimeout(resolve, 500))
        handleExecute(true)
        return
      }
    } finally {
      setIsExecuting(false)
      if (!skipRetry) {
        setRetryCount(0)
      }
    }
  }, [node, isDeactivated, inputData, retryCount, maxRetries, mockExecute, addLog])

  // Clear logs
  const handleClearLogs = useCallback(() => {
    setExecutionLogs([])
    setOutputData(null)
    setExecutionTime(0)
    setRetryCount(0)
  }, [])

  // Download logs
  const handleDownloadLogs = useCallback(() => {
    const logData = {
      node_id: node?.id,
      node_type: node?.type,
      execution_logs: executionLogs,
      output_data: outputData,
      execution_time_ms: executionTime,
      export_timestamp: new Date().toISOString()
    }
    
    const blob = new Blob([JSON.stringify(logData, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `node-test-${node?.id}-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }, [node, executionLogs, outputData, executionTime])

  // Deactivate/activate node
  const handleToggleDeactivate = useCallback(() => {
    if (!node) return
    
    const newState = !isDeactivated
    setIsDeactivated(newState)
    
    if (newState) {
      addLog('info', 'Node deactivated - will be skipped during workflow execution')
    } else {
      addLog('info', 'Node activated')
    }
    
    if (onNodeDeactivate) {
      onNodeDeactivate(node.id, newState)
    }
  }, [node, isDeactivated, addLog, onNodeDeactivate])

  // Context menu actions
  const handleContextMenuAction = useCallback((action: string) => {
    if (!node) return
    
    switch (action) {
      case 'execute':
        handleExecute()
        break
      case 'deactivate':
        handleToggleDeactivate()
        break
      case 'duplicate':
        addLog('info', `Duplicate node - would create copy of ${node.id}`)
        break
      case 'delete':
        if (confirm('Are you sure you want to delete this node?')) {
          if (onNodeDelete) onNodeDelete(node.id)
        }
        break
      case 'clear_data':
        setInputData('')
        setOutputData(null)
        addLog('info', 'Input/output data cleared')
        break
      case 'reset_settings':
        addLog('info', 'Reset node settings to defaults')
        break
    }
  }, [node, handleExecute, handleToggleDeactivate, onNodeDelete, addLog])

  // Get log icon
  const getLogIcon = (level: ExecutionLog['level']) => {
    switch (level) {
      case 'success':
        return <CheckCircle2 className="h-3 w-3 text-green-500" />
      case 'error':
        return <XCircle className="h-3 w-3 text-red-500" />
      case 'warning':
        return <AlertCircle className="h-3 w-3 text-yellow-500" />
      default:
        return <Terminal className="h-3 w-3 text-blue-500" />
    }
  }

  // Get log background color
  const getLogBg = (level: ExecutionLog['level']) => {
    switch (level) {
      case 'success':
        return 'bg-green-50 border-green-200'
      case 'error':
        return 'bg-red-50 border-red-200'
      case 'warning':
        return 'bg-yellow-50 border-yellow-200'
      default:
        return 'bg-muted/50 border-muted'
    }
  }

  if (!node) {
    return (
      <div className={`w-80 border-l bg-muted/30 ${className}`}>
        <div className="p-4 text-center text-sm text-muted-foreground">
          <Zap className="h-8 w-8 mx-auto mb-2 opacity-50" />
          <p>Select a node to test</p>
        </div>
      </div>
    )
  }

  return (
    <div className={`w-96 border-l bg-muted/30 ${className}`}>
      <div className="p-4 space-y-4 h-full flex flex-col max-h-[calc(100vh-8rem)]">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className={`p-1 rounded ${isDeactivated ? 'bg-gray-200' : 'bg-green-100 text-green-600'}`}>
              <Zap className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold flex items-center gap-2">
                {node.data.label || node.type}
                {isDeactivated && <Badge variant="secondary" className="text-xs">Deactivated</Badge>}
              </h3>
              <p className="text-xs text-muted-foreground">{node.id}</p>
            </div>
          </div>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                <MoreVertical className="h-4 w-4" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem onClick={() => handleContextMenuAction('execute')}>
                <Play className="h-4 w-4 mr-2" />
                Execute
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleContextMenuAction('deactivate')}>
                {isDeactivated ? (
                  <>
                    <Play className="h-4 w-4 mr-2" />
                    Activate
                  </>
                ) : (
                  <>
                    <Pause className="h-4 w-4 mr-2" />
                    Deactivate
                  </>
                )}
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleContextMenuAction('duplicate')}>
                <Copy className="h-4 w-4 mr-2" />
                Duplicate
              </DropdownMenuItem>
              <Separator />
              <DropdownMenuItem onClick={() => handleContextMenuAction('clear_data')}>
                <RotateCcw className="h-4 w-4 mr-2" />
                Clear Data
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleContextMenuAction('reset_settings')}>
                <Settings className="h-4 w-4 mr-2" />
                Reset Settings
              </DropdownMenuItem>
              <Separator />
              <DropdownMenuItem 
                onClick={() => handleContextMenuAction('delete')}
                className="text-destructive"
              >
                <Trash2 className="h-4 w-4 mr-2" />
                Delete
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        {/* Node Info */}
        <Card className="p-3">
          <div className="space-y-2 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-medium">Type:</span>
              <Badge variant="secondary">{node.type}</Badge>
            </div>
            <div className="flex items-center justify-between">
              <span className="font-medium">Execute Once:</span>
              <Switch
                checked={node.data.settings?.executeOnce || false}
                disabled={isDeactivated}
                onCheckedChange={(checked) => {
                  addLog('info', `Execute Once ${checked ? 'enabled' : 'disabled'}`)
                }}
              />
            </div>
            <div className="flex items-center justify-between">
              <span className="font-medium">Retry On Fail:</span>
              <Switch
                checked={node.data.settings?.retryOnFail || false}
                disabled={isDeactivated}
                onCheckedChange={(checked) => {
                  addLog('info', `Retry On Fail ${checked ? 'enabled' : 'disabled'}`)
                }}
              />
            </div>
            {node.data.settings?.retryOnFail && (
              <div className="flex items-center justify-between pl-4">
                <span className="font-medium">Max Retries:</span>
                <Input
                  type="number"
                  value={maxRetries}
                  onChange={(e) => setMaxRetries(parseInt(e.target.value) || 1)}
                  className="h-6 w-16 text-xs"
                  min={1}
                  max={10}
                />
              </div>
            )}
          </div>
        </Card>

        {/* Input Data */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <Label className="text-xs font-medium">Input Data (JSON)</Label>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setInputData('')}
              className="h-6 px-2 text-xs"
            >
              Clear
            </Button>
          </div>
          <Textarea
            value={inputData}
            onChange={(e) => setInputData(e.target.value)}
            placeholder='{"key": "value"}'
            className="min-h-[100px] text-xs font-mono text-xs"
            disabled={isExecuting || isDeactivated}
          />
        </div>

        {/* Execute Button */}
        <Button
          onClick={() => handleExecute()}
          disabled={isExecuting || isDeactivated}
          className="w-full"
        >
          {isExecuting ? (
            <>
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              Executing...
            </>
          ) : (
            <>
              <Play className="h-4 w-4 mr-2" />
              Test Node
            </>
          )}
        </Button>

        {/* Output Data */}
        {outputData && (
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <Label className="text-xs font-medium">Output Data</Label>
              <div className="flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="h-3 w-3" />
                {executionTime}ms
              </div>
            </div>
            <Card className="p-3 bg-muted/50">
              <pre className="text-xs font-mono whitespace-pre-wrap break-all overflow-x-auto">
                {JSON.stringify(outputData, null, 2)}
              </pre>
            </Card>
          </div>
        )}

        {/* Logs Section */}
        <div className="flex-1 flex flex-col min-h-0">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <Label className="text-xs font-medium">Execution Logs</Label>
              <Badge variant="outline" className="text-xs">
                {executionLogs.length}
              </Badge>
            </div>
            <div className="flex gap-1">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowLogs(!showLogs)}
                className="h-6 px-2"
              >
                {showLogs ? <EyeOff className="h-3 w-3" /> : <Eye className="h-3 w-3" />}
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleClearLogs}
                className="h-6 px-2"
                disabled={executionLogs.length === 0}
              >
                <RotateCcw className="h-3 w-3" />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleDownloadLogs}
                className="h-6 px-2"
                disabled={executionLogs.length === 0}
              >
                <Download className="h-3 w-3" />
              </Button>
            </div>
          </div>

          {showLogs && (
            <div className="flex-1 overflow-y-auto space-y-1">
              {executionLogs.length === 0 ? (
                <div className="text-center py-8 text-xs text-muted-foreground">
                  No execution logs yet
                </div>
              ) : (
                executionLogs.map((log, index) => (
                  <div
                    key={index}
                    className={`border rounded-md p-2 ${getLogBg(log.level)} cursor-pointer hover:opacity-80 transition-opacity`}
                    onClick={() => setSelectedLogIndex(index === selectedLogIndex ? null : index)}
                  >
                    <div className="flex items-start gap-2">
                      {getLogIcon(log.level)}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs font-medium">{log.message}</span>
                          <span className="text-xs text-muted-foreground">
                            {new Date(log.timestamp).toLocaleTimeString()}
                          </span>
                        </div>
                        {selectedLogIndex === index && log.details && (
                          <pre className="text-xs bg-background p-2 rounded mt-1 overflow-x-auto">
                            {JSON.stringify(log.details, null, 2)}
                          </pre>
                        )}
                      </div>
                    </div>
                  </div>
                ))
              )}
              <div ref={logsEndRef} />
            </div>
          )}
        </div>

        {/* Advanced Settings */}
        <div>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setShowAdvanced(!showAdvanced)}
            className="w-full"
          >
            {showAdvanced ? <ChevronDown className="h-4 w-4 mr-2" /> : <ChevronRight className="h-4 w-4 mr-2" />}
            Advanced Settings
          </Button>
          
          {showAdvanced && (
            <Card className="p-3 mt-2">
              <div className="space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-medium">On Error:</span>
                  <Badge variant="secondary">
                    {node.data.settings?.onError || 'stop'}
                  </Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="font-medium">Always Output Data:</span>
                  <Switch
                    checked={node.data.settings?.alwaysOutputData || false}
                    disabled={isDeactivated}
                  />
                </div>
                <div className="flex items-center justify-between">
                  <span className="font-medium">Display Note:</span>
                  <Switch
                    checked={node.data.settings?.displayNote || false}
                    disabled={isDeactivated}
                  />
                </div>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
