/**
 * Guardrails Node Configuration Component
 *
 * Allows users to configure safety checks:
 * - Add multiple validation rules
 * - Set failure behavior (stop/continue)
 * - Configure error messages
 */

import { useState } from 'react'
import { Shield, Plus, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Card } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

interface GuardrailRule {
  id: string
  type: string
  value: string
  message: string
}

interface GuardrailsNodeConfigProps {
  nodeId: string
  data: any
  onChange: (nodeId: string, data: any) => void
}

export function GuardrailsNodeConfig({ nodeId, data, onChange }: GuardrailsNodeConfigProps) {
  const [rules, setRules] = useState<GuardrailRule[]>(data.rules || [])
  const [failureBehavior, setFailureBehavior] = useState(data.failureBehavior || 'stop')

  const addRule = () => {
    const newRule: GuardrailRule = {
      id: `rule-${Date.now()}`,
      type: 'contains',
      value: '',
      message: 'Validation failed',
    }
    setRules([...rules, newRule])
  }

  const removeRule = (id: string) => {
    setRules(rules.filter((r) => r.id !== id))
  }

  const updateRule = (id: string, field: keyof GuardrailRule, value: string) => {
    setRules(
      rules.map((r) =>
        r.id === id ? { ...r, [field]: value } : r
      )
    )
  }

  const handleSave = () => {
    onChange(nodeId, {
      ...data,
      rules,
      failureBehavior,
    })
  }

  const ruleTypes = [
    { value: 'contains', label: 'Contains text' },
    { value: 'not_contains', label: 'Does not contain' },
    { value: 'matches_regex', label: 'Matches regex' },
    { value: 'min_length', label: 'Min length' },
    { value: 'max_length', label: 'Max length' },
    { value: 'no_pii', label: 'No PII detected' },
    { value: 'no_profanity', label: 'No profanity' },
    { value: 'safe_content', label: 'Safe content only' },
  ]

  return (
    <Card className="p-4 space-y-4 max-h-[600px] overflow-y-auto">
      <div className="flex items-center gap-2 mb-4">
        <Shield className="h-5 w-5 text-red-500" />
        <h3 className="font-semibold">Guardrails Configuration</h3>
      </div>

      <div className="space-y-2">
        <Label>Failure Behavior</Label>
        <Select value={failureBehavior} onValueChange={setFailureBehavior}>
          <SelectTrigger>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="stop">Stop workflow</SelectItem>
            <SelectItem value="continue">Continue with warning</SelectItem>
            <SelectItem value="retry">Retry previous step</SelectItem>
          </SelectContent>
        </Select>
        <p className="text-xs text-muted-foreground">
          What happens when a guardrail check fails
        </p>
      </div>

      <div className="space-y-3 border-t pt-4">
        <div className="flex items-center justify-between">
          <Label className="text-base">Validation Rules</Label>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={addRule}
          >
            <Plus className="h-3 w-3 mr-1" />
            Add Rule
          </Button>
        </div>

        {rules.length === 0 ? (
          <div className="p-4 border border-dashed rounded-md text-center text-sm text-muted-foreground">
            No rules configured. Click "Add Rule" to create safety checks.
          </div>
        ) : (
          <div className="space-y-3">
            {rules.map((rule, index) => (
              <Card key={rule.id} className="p-3 space-y-3 relative">
                <div className="flex items-center justify-between">
                  <Badge variant="outline">Rule {index + 1}</Badge>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => removeRule(rule.id)}
                  >
                    <X className="h-3 w-3" />
                  </Button>
                </div>

                <div className="space-y-2">
                  <Label className="text-xs">Rule Type</Label>
                  <Select
                    value={rule.type}
                    onValueChange={(value) => updateRule(rule.id, 'type', value)}
                  >
                    <SelectTrigger className="h-8">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {ruleTypes.map((type) => (
                        <SelectItem key={type.value} value={type.value}>
                          {type.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label className="text-xs">Value / Pattern</Label>
                  <Input
                    placeholder={
                      rule.type.includes('length')
                        ? 'e.g., 100'
                        : rule.type === 'matches_regex'
                        ? 'e.g., ^[A-Za-z0-9]+$'
                        : 'e.g., sensitive keyword'
                    }
                    value={rule.value}
                    onChange={(e) => updateRule(rule.id, 'value', e.target.value)}
                    className="h-8 text-sm"
                  />
                </div>

                <div className="space-y-2">
                  <Label className="text-xs">Error Message</Label>
                  <Textarea
                    placeholder="Message to show when this check fails"
                    value={rule.message}
                    onChange={(e) => updateRule(rule.id, 'message', e.target.value)}
                    rows={2}
                    className="text-sm"
                  />
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      <div className="bg-muted p-3 rounded-md text-sm">
        <p className="font-medium mb-2">How it works:</p>
        <ul className="space-y-1 text-muted-foreground text-xs">
          <li>• All rules are evaluated on the incoming message/data</li>
          <li>• Rules are checked in order from top to bottom</li>
          <li>• First failed rule triggers the failure behavior</li>
          <li>• Use guardrails to prevent unsafe or invalid inputs</li>
        </ul>
      </div>

      <Button onClick={handleSave} className="w-full">
        Save Configuration
      </Button>
    </Card>
  )
}
