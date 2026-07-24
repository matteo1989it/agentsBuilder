'use client'

/**
 * Test Workflow Dialog
 *
 * Allows users to test workflow execution and view results.
 */

import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Play,
  Loader2,
  CheckCircle2,
  XCircle,
  ChevronDown,
  ChevronRight,
  Clock,
  AlertCircle,
} from 'lucide-react'
import { apiClient } from '@/lib/api'
import type { WorkflowExecutionResponse, WorkflowStepResult } from '@/types'

interface TestWorkflowDialogProps {
  workflowId: string
  workflowName: string
  isOpen: boolean
  onClose: () => void
}

function StepResultCard({ step, index }: { step: WorkflowStepResult; index: number }) {
  const [isExpanded, setIsExpanded] = useState(step.status === 'error')

  const statusIcon = {
    success: <CheckCircle2 className="h-4 w-4 text-green-500" />,
    error: <XCircle className="h-4 w-4 text-red-500" />,
    skipped: <AlertCircle className="h-4 w-4 text-yellow-500" />,
  }[step.status]

  const statusColor = {
    success: 'border-green-200 bg-green-50',
    error: 'border-red-200 bg-red-50',
    skipped: 'border-yellow-200 bg-yellow-50',
  }[step.status]

  return (
    <div className={`border rounded-md ${statusColor}`}>
      <button
        className="w-full px-3 py-2 flex items-center gap-2 text-left"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        {isExpanded ? (
          <ChevronDown className="h-4 w-4" />
        ) : (
          <ChevronRight className="h-4 w-4" />
        )}
        {statusIcon}
        <span className="font-medium text-sm">
          {index + 1}. {step.node_type}
        </span>
        <span className="text-xs text-muted-foreground ml-auto flex items-center gap-1">
          <Clock className="h-3 w-3" />
          {step.duration_ms}ms
        </span>
      </button>
      {isExpanded && (
        <div className="px-3 pb-3 space-y-2">
          <div className="text-xs text-muted-foreground">
            Node ID: <code className="bg-muted px-1 rounded">{step.node_id}</code>
          </div>
          {step.output && (
            <div className="space-y-1">
              <div className="text-xs font-medium">Output:</div>
              <pre className="text-xs bg-background p-2 rounded border overflow-x-auto max-h-40">
                {step.output}
              </pre>
            </div>
          )}
          {step.error && (
            <div className="space-y-1">
              <div className="text-xs font-medium text-red-600">Error:</div>
              <pre className="text-xs bg-red-100 text-red-800 p-2 rounded border border-red-200 overflow-x-auto">
                {step.error}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export function TestWorkflowDialog({
  workflowId,
  workflowName,
  isOpen,
  onClose,
}: TestWorkflowDialogProps) {
  const [message, setMessage] = useState('')
  const [contextJson, setContextJson] = useState('{}')
  const [result, setResult] = useState<WorkflowExecutionResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const executeMutation = useMutation({
    mutationFn: async () => {
      let context = {}
      try {
        context = JSON.parse(contextJson)
      } catch (e) {
        throw new Error('Invalid context JSON')
      }
      return apiClient.executeWorkflow(workflowId, {
        message,
        context,
      })
    },
    onSuccess: (data) => {
      setResult(data)
      setError(null)
    },
    onError: (err: Error) => {
      setError(err.message)
      setResult(null)
    },
  })

  const handleExecute = () => {
    if (!message.trim()) {
      setError('Please enter a test message')
      return
    }
    setError(null)
    executeMutation.mutate()
  }

  const handleClose = () => {
    setResult(null)
    setError(null)
    onClose()
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Test Workflow</DialogTitle>
          <DialogDescription>
            Test "{workflowName}" with a sample message
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {/* Input Section */}
          <div className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="test-message">Test Message</Label>
              <Textarea
                id="test-message"
                placeholder="Enter a message to test the workflow..."
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                rows={3}
                disabled={executeMutation.isPending}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="test-context">
                Context Variables (JSON)
                <span className="text-xs text-muted-foreground ml-2">Optional</span>
              </Label>
              <Textarea
                id="test-context"
                placeholder='{"key": "value"}'
                value={contextJson}
                onChange={(e) => setContextJson(e.target.value)}
                rows={2}
                className="font-mono text-sm"
                disabled={executeMutation.isPending}
              />
            </div>

            <Button
              onClick={handleExecute}
              disabled={executeMutation.isPending || !message.trim()}
              className="w-full"
            >
              {executeMutation.isPending ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Executing...
                </>
              ) : (
                <>
                  <Play className="h-4 w-4 mr-2" />
                  Execute Workflow
                </>
              )}
            </Button>
          </div>

          {/* Error Display */}
          {error && (
            <Card className="p-4 border-red-200 bg-red-50">
              <div className="flex items-start gap-2">
                <XCircle className="h-5 w-5 text-red-500 mt-0.5" />
                <div>
                  <div className="font-medium text-red-800">Execution Failed</div>
                  <div className="text-sm text-red-600">{error}</div>
                </div>
              </div>
            </Card>
          )}

          {/* Results Section */}
          {result && (
            <div className="space-y-4">
              {/* Summary Card */}
              <Card className={`p-4 ${
                result.status === 'completed'
                  ? 'border-green-200 bg-green-50'
                  : 'border-red-200 bg-red-50'
              }`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    {result.status === 'completed' ? (
                      <CheckCircle2 className="h-5 w-5 text-green-500" />
                    ) : (
                      <XCircle className="h-5 w-5 text-red-500" />
                    )}
                    <div>
                      <div className="font-medium">
                        {result.status === 'completed'
                          ? 'Workflow Completed'
                          : 'Workflow Failed'}
                      </div>
                      <div className="text-xs text-muted-foreground">
                        Execution ID: {result.execution_id}
                      </div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-medium">{result.duration_ms}ms</div>
                    <div className="text-xs text-muted-foreground">
                      {result.steps.length} steps
                    </div>
                  </div>
                </div>
              </Card>

              {/* Final Output */}
              {result.final_output && (
                <div className="space-y-2">
                  <Label>Final Output</Label>
                  <Card className="p-4 bg-muted/50">
                    <pre className="text-sm whitespace-pre-wrap">
                      {result.final_output}
                    </pre>
                  </Card>
                </div>
              )}

              {/* Step Results */}
              <div className="space-y-2">
                <Label>Execution Steps</Label>
                <div className="space-y-2">
                  {result.steps.map((step, index) => (
                    <StepResultCard key={step.node_id} step={step} index={index} />
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  )
}
