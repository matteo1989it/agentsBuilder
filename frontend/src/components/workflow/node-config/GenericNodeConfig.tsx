/**
 * Generic Node Configuration Component
 *
 * Used for simpler node types:
 * - Set State: Configure variable assignments
 * - Transform: Data transformation logic
 * - File Search: RAG query configuration
 * - Classify: Classification rules
 * - User Approval: Approval message
 * - Note: Documentation text
 */

import { useState } from 'react'
import { Database, Shuffle, FileSearch, Tag, UserCheck, StickyNote, LucideIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Card } from '@/components/ui/card'

interface GenericNodeConfigProps {
  nodeId: string
  nodeType: string
  data: any
  onChange: (nodeId: string, data: any) => void
}

const nodeTypeConfigs: Record<string, {
  icon: LucideIcon
  color: string
  title: string
  fields: Array<{
    key: string
    label: string
    type: 'text' | 'textarea' | 'number'
    placeholder: string
    description: string
  }>
}> = {
  setstate: {
    icon: Database,
    color: 'text-pink-500',
    title: 'Set State',
    fields: [
      {
        key: 'variableName',
        label: 'Variable Name',
        type: 'text',
        placeholder: 'e.g., context.user_score',
        description: 'Variable to set (use scope prefix: context.*, session.*, etc.)',
      },
      {
        key: 'value',
        label: 'Value',
        type: 'textarea',
        placeholder: 'e.g., {{context.previous_result}} + 10',
        description: 'Value to assign (can use variable interpolation)',
      },
    ],
  },
  transform: {
    icon: Shuffle,
    color: 'text-teal-500',
    title: 'Transform',
    fields: [
      {
        key: 'inputVariable',
        label: 'Input Variable',
        type: 'text',
        placeholder: 'e.g., context.raw_data',
        description: 'Variable containing data to transform',
      },
      {
        key: 'transformation',
        label: 'Transformation',
        type: 'textarea',
        placeholder: 'e.g., JSON.parse({{input}})',
        description: 'Transformation expression (JavaScript-like syntax)',
      },
      {
        key: 'outputVariable',
        label: 'Output Variable',
        type: 'text',
        placeholder: 'e.g., context.parsed_data',
        description: 'Variable to store transformed result',
      },
    ],
  },
  filesearch: {
    icon: FileSearch,
    color: 'text-blue-500',
    title: 'File Search (RAG)',
    fields: [
      {
        key: 'query',
        label: 'Search Query',
        type: 'textarea',
        placeholder: 'e.g., {{user.message}}',
        description: 'Search query (can use variables)',
      },
      {
        key: 'topK',
        label: 'Results Count',
        type: 'number',
        placeholder: '5',
        description: 'Number of relevant chunks to retrieve (1-20)',
      },
      {
        key: 'outputVariable',
        label: 'Output Variable',
        type: 'text',
        placeholder: 'e.g., context.search_results',
        description: 'Variable to store retrieved documents',
      },
    ],
  },
  classify: {
    icon: Tag,
    color: 'text-yellow-500',
    title: 'Classify',
    fields: [
      {
        key: 'inputVariable',
        label: 'Input to Classify',
        type: 'text',
        placeholder: 'e.g., user.message',
        description: 'Variable containing text to classify',
      },
      {
        key: 'categories',
        label: 'Categories',
        type: 'textarea',
        placeholder: 'question, feedback, complaint, other',
        description: 'Comma-separated list of categories',
      },
      {
        key: 'outputVariable',
        label: 'Output Variable',
        type: 'text',
        placeholder: 'e.g., context.message_category',
        description: 'Variable to store classification result',
      },
    ],
  },
  userapproval: {
    icon: UserCheck,
    color: 'text-green-600',
    title: 'User Approval',
    fields: [
      {
        key: 'message',
        label: 'Approval Message',
        type: 'textarea',
        placeholder: 'Please review and approve: {{context.action}}',
        description: 'Message to display to approver',
      },
      {
        key: 'timeout',
        label: 'Timeout (seconds)',
        type: 'number',
        placeholder: '300',
        description: 'How long to wait for approval (0 = no timeout)',
      },
    ],
  },
  note: {
    icon: StickyNote,
    color: 'text-gray-400',
    title: 'Note',
    fields: [
      {
        key: 'text',
        label: 'Note Text',
        type: 'textarea',
        placeholder: 'Add documentation about this workflow section...',
        description: 'Markdown-formatted note (for documentation only, not executed)',
      },
    ],
  },
}

export function GenericNodeConfig({ nodeId, nodeType, data, onChange }: GenericNodeConfigProps) {
  const config = nodeTypeConfigs[nodeType]
  const [values, setValues] = useState<Record<string, any>>(
    config.fields.reduce((acc, field) => {
      acc[field.key] = data[field.key] || ''
      return acc
    }, {} as Record<string, any>)
  )

  if (!config) {
    return (
      <Card className="p-4">
        <p className="text-sm text-muted-foreground">
          No configuration available for node type: {nodeType}
        </p>
      </Card>
    )
  }

  const Icon = config.icon

  const handleChange = (key: string, value: any) => {
    setValues({
      ...values,
      [key]: value,
    })
  }

  const handleSave = () => {
    onChange(nodeId, {
      ...data,
      ...values,
    })
  }

  return (
    <Card className="p-4 space-y-4">
      <div className="flex items-center gap-2 mb-4">
        <Icon className={`h-5 w-5 ${config.color}`} />
        <h3 className="font-semibold">{config.title} Configuration</h3>
      </div>

      {config.fields.map((field) => (
        <div key={field.key} className="space-y-2">
          <Label>{field.label}</Label>
          {field.type === 'textarea' ? (
            <Textarea
              placeholder={field.placeholder}
              value={values[field.key]}
              onChange={(e) => handleChange(field.key, e.target.value)}
              rows={3}
              className={field.key.includes('Variable') || field.key === 'transformation' ? 'font-mono text-sm' : ''}
            />
          ) : field.type === 'number' ? (
            <Input
              type="number"
              placeholder={field.placeholder}
              value={values[field.key]}
              onChange={(e) => handleChange(field.key, Number(e.target.value))}
            />
          ) : (
            <Input
              placeholder={field.placeholder}
              value={values[field.key]}
              onChange={(e) => handleChange(field.key, e.target.value)}
              className={field.key.includes('Variable') ? 'font-mono text-sm' : ''}
            />
          )}
          <p className="text-xs text-muted-foreground">{field.description}</p>
        </div>
      ))}

      <Button onClick={handleSave} className="w-full">
        Save Configuration
      </Button>
    </Card>
  )
}
