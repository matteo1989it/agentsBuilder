/**
 * While Loop Node Configuration Component
 *
 * Allows users to configure loop behavior:
 * - Set loop condition
 * - Configure max iterations
 * - Set loop variable
 */

import { useState } from 'react'
import { Repeat, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Card } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'

interface WhileNodeConfigProps {
  nodeId: string
  data: any
  onChange: (nodeId: string, data: any) => void
}

export function WhileNodeConfig({ nodeId, data, onChange }: WhileNodeConfigProps) {
  const [condition, setCondition] = useState(data.condition || '')
  const [maxIterations, setMaxIterations] = useState(data.maxIterations || 100)
  const [loopVariable, setLoopVariable] = useState(data.loopVariable || 'context.loop_count')
  const [conditionError, setConditionError] = useState('')

  const handleSave = () => {
    // Basic validation
    if (!condition.trim()) {
      setConditionError('Condition cannot be empty')
      return
    }

    if (maxIterations < 1 || maxIterations > 1000) {
      setConditionError('Max iterations must be between 1 and 1000')
      return
    }

    setConditionError('')
    onChange(nodeId, {
      ...data,
      condition,
      maxIterations,
      loopVariable,
    })
  }

  return (
    <Card className="p-4 space-y-4">
      <div className="flex items-center gap-2 mb-4">
        <Repeat className="h-5 w-5 text-indigo-500" />
        <h3 className="font-semibold">While Loop Configuration</h3>
      </div>

      <div className="space-y-2">
        <Label>Loop Condition</Label>
        <Textarea
          placeholder="e.g., {{context.attempts}} < 3"
          value={condition}
          onChange={(e) => setCondition(e.target.value)}
          rows={3}
          className="font-mono text-sm"
        />
        <p className="text-xs text-muted-foreground">
          Loop continues while this condition is true. Examples:
        </p>
        <ul className="text-xs text-muted-foreground space-y-1">
          <li>• {'{{'}{'{'}context.retry_count{'}}'}{'}}'} {'<'} 5</li>
          <li>• {'{{'}{'{'}context.success{'}}'}{'}}'} == false</li>
          <li>• {'{{'}{'{'}session.items_remaining{'}}'}{'}}'} {'>'} 0</li>
        </ul>
      </div>

      {conditionError && (
        <div className="flex items-start gap-2 p-3 bg-destructive/10 border border-destructive rounded-md">
          <AlertCircle className="h-4 w-4 text-destructive mt-0.5" />
          <p className="text-sm text-destructive">{conditionError}</p>
        </div>
      )}

      <div className="space-y-2">
        <Label>Max Iterations</Label>
        <Input
          type="number"
          min="1"
          max="1000"
          value={maxIterations}
          onChange={(e) => setMaxIterations(Number(e.target.value))}
        />
        <p className="text-xs text-muted-foreground">
          Safety limit to prevent infinite loops (1-1000)
        </p>
      </div>

      <div className="space-y-2">
        <Label>Loop Counter Variable</Label>
        <Input
          placeholder="e.g., context.loop_count"
          value={loopVariable}
          onChange={(e) => setLoopVariable(e.target.value)}
          className="font-mono text-sm"
        />
        <p className="text-xs text-muted-foreground">
          Variable to track current iteration number (starts at 0)
        </p>
      </div>

      <div className="space-y-2">
        <Label>Available Variable Scopes</Label>
        <div className="flex flex-wrap gap-2">
          <Badge variant="outline">system.*</Badge>
          <Badge variant="outline">organization.*</Badge>
          <Badge variant="outline">agent.*</Badge>
          <Badge variant="outline">user.*</Badge>
          <Badge variant="outline">session.*</Badge>
          <Badge variant="outline">context.*</Badge>
        </div>
      </div>

      <div className="bg-muted p-3 rounded-md text-sm">
        <p className="font-medium mb-2">How it works:</p>
        <ul className="space-y-1 text-muted-foreground">
          <li>• Condition is evaluated before each iteration</li>
          <li>• If <span className="text-green-600 font-semibold">true</span>, continues to top output (loop body) →</li>
          <li>• If <span className="text-red-600 font-semibold">false</span>, exits to bottom output →</li>
          <li>• Loop body should connect back to this node's input</li>
          <li>• Safety limit prevents runaway loops</li>
        </ul>
      </div>

      <Button onClick={handleSave} className="w-full">
        Save Configuration
      </Button>
    </Card>
  )
}
