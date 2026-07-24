/**
 * If/Else Node Configuration Component
 *
 * Allows users to configure conditional branching:
 * - Set condition expression
 * - Preview variables available
 * - Test condition syntax
 */

import { useState } from 'react'
import { GitBranch, AlertCircle } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Card } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'

interface IfElseNodeConfigProps {
  nodeId: string
  data: any
  onChange: (nodeId: string, data: any) => void
}

export function IfElseNodeConfig({ nodeId, data, onChange }: IfElseNodeConfigProps) {
  const [condition, setCondition] = useState(data.condition || '')
  const [conditionError, setConditionError] = useState('')

  const handleSave = () => {
    // Basic validation
    if (!condition.trim()) {
      setConditionError('Condition cannot be empty')
      return
    }

    // Check for basic syntax (contains comparison operator)
    const hasOperator = /[<>=!]+/.test(condition)
    if (!hasOperator) {
      setConditionError('Condition must include a comparison operator (<, >, ==, !=, etc.)')
      return
    }

    setConditionError('')
    onChange(nodeId, {
      ...data,
      condition,
    })
  }

  return (
    <Card className="p-4 space-y-4">
      <div className="flex items-center gap-2 mb-4">
        <GitBranch className="h-5 w-5 text-orange-500" />
        <h3 className="font-semibold">If/Else Configuration</h3>
      </div>

      <div className="space-y-2">
        <Label>Condition Expression</Label>
        <Textarea
          placeholder="e.g., {{context.engagement_rate}} < 5"
          value={condition}
          onChange={(e) => setCondition(e.target.value)}
          rows={3}
          className="font-mono text-sm"
        />
        <p className="text-xs text-muted-foreground">
          Use variable interpolation with {'{{'} {'}}'}. Examples:
        </p>
        <ul className="text-xs text-muted-foreground space-y-1">
          <li>• {'{{'}{'{'}context.score{'}}'}{'}}'} {'>'} 80</li>
          <li>• {'{{'}{'{'}user.role{'}}'}{'}}'} == "admin"</li>
          <li>• {'{{'}{'{'}session.attempts{'}}'}{'}}'} {'<'} 3</li>
        </ul>
      </div>

      {conditionError && (
        <div className="flex items-start gap-2 p-3 bg-destructive/10 border border-destructive rounded-md">
          <AlertCircle className="h-4 w-4 text-destructive mt-0.5" />
          <p className="text-sm text-destructive">{conditionError}</p>
        </div>
      )}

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
          <li>• If condition is <span className="text-green-600 font-semibold">true</span>, flow continues to top output →</li>
          <li>• If condition is <span className="text-red-600 font-semibold">false</span>, flow continues to bottom output →</li>
        </ul>
      </div>

      <Button onClick={handleSave} className="w-full">
        Save Configuration
      </Button>
    </Card>
  )
}
