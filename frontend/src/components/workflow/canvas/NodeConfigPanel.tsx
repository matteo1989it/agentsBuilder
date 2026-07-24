/**
 * Node Configuration Panel for Custom Canvas
 * 
 * Provides configuration UI for selected nodes in the workflow.
 * Integrates with the node factory system for dynamic schemas.
 */

import React, { useState, useEffect } from 'react'
import { Card } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { Badge } from '@/components/ui/badge'
import { 
  X,
  Settings,
  Info,
  AlertTriangle,
  CheckCircle
} from 'lucide-react'
import { apiClient } from '@/lib/api'
import { useAuth } from '@/lib/auth/auth-context'

// Types
interface NodeInfo {
  type: string
  name: string
  description: string
  category: string
  icon?: string
  color?: string
  config_schema: Record<string, any>
  input_ports: Array<Record<string, any>>
  output_ports: Array<Record<string, any>>
}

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

interface NodeConfigPanelProps {
  node: CanvasNode | null
  onNodeDataChange: (nodeId: string, data: Record<string, any>) => void
  onNodeDelete: (nodeId: string) => void
  className?: string
}

export const NodeConfigPanel: React.FC<NodeConfigPanelProps> = ({
  node,
  onNodeDataChange,
  onNodeDelete,
  className = ""
}) => {
  const { isAuthenticated, isLoading: isAuthLoading, accessToken } = useAuth()
  const [nodeInfo, setNodeInfo] = useState<NodeInfo | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [formData, setFormData] = useState<Record<string, any>>({})
  const [validationErrors, setValidationErrors] = useState<Record<string, string>>({})

  const fallbackNodeInfo: Record<string, NodeInfo> = {
    start_trigger: {
      type: 'start_trigger',
      name: 'Start',
      description: 'Manually starts workflow execution',
      category: 'trigger',
      icon: 'play',
      color: '#10b981',
      config_schema: {},
      input_ports: [],
      output_ports: [{ name: 'output', type: 'any' }]
    },
    webhook_trigger: {
      type: 'webhook_trigger',
      name: 'Webhook',
      description: 'Triggers workflow via webhook',
      category: 'trigger',
      icon: 'webhook',
      color: '#3b82f6',
      config_schema: {},
      input_ports: [{ name: 'webhook_data', type: 'object' }],
      output_ports: [{ name: 'trigger_data', type: 'object' }]
    },
    workflow_orchestrator: {
      type: 'workflow_orchestrator',
      name: 'Workflow Orchestrator',
      description: 'AI-powered workflow creation and management',
      category: 'ai',
      icon: 'brain',
      color: '#ec4899',
      config_schema: {
        type: 'object',
        properties: {
          description: { type: 'string', description: 'Workflow description', format: 'textarea' },
          mode: { type: 'string', description: 'Generation mode' }
        }
      },
      input_ports: [{ name: 'description', type: 'string' }],
      output_ports: [{ name: 'workflow', type: 'object' }]
    },
    agent_action: {
      type: 'agent_action',
      name: 'AI Agent',
      description: 'Executes an AI agent',
      category: 'ai',
      icon: 'bot',
      color: '#8b5cf6',
      config_schema: {
        type: 'object',
        properties: {
          agent_id: { type: 'string', description: 'Agent ID' },
          message: { type: 'string', description: 'Message to agent' }
        }
      },
      input_ports: [{ name: 'message', type: 'string' }],
      output_ports: [{ name: 'response', type: 'string' }]
    },
    script_execution: {
      type: 'script_execution',
      name: 'Script',
      description: 'Executes local scripts',
      category: 'action',
      icon: 'terminal',
      color: '#ef4444',
      config_schema: {
        type: 'object',
        properties: {
          script_type: { type: 'string', description: 'Script language' },
          script_content: { type: 'string', description: 'Script content', format: 'textarea' }
        }
      },
      input_ports: [{ name: 'input_data', type: 'any' }],
      output_ports: [{ name: 'stdout', type: 'string' }]
    },
    content_generator: {
      type: 'content_generator',
      name: 'Content Generator',
      description: 'Generates media content using AI',
      category: 'ai',
      icon: 'file-text',
      color: '#f59e0b',
      config_schema: {
        type: 'object',
        properties: {
          topic: { type: 'string', description: 'Content topic' },
          tone: { type: 'string', description: 'Tone' }
        }
      },
      input_ports: [{ name: 'prompt', type: 'string' }],
      output_ports: [{ name: 'content', type: 'string' }]
    },
    social_publisher: {
      type: 'social_publisher',
      name: 'Social Publisher',
      description: 'Publishes content to social media',
      category: 'integration',
      icon: 'share-2',
      color: '#06b6d4',
      config_schema: {
        type: 'object',
        properties: {
          platform: { type: 'string', description: 'Platform' },
          schedule_time: { type: 'string', description: 'Schedule time' }
        }
      },
      input_ports: [{ name: 'content', type: 'string' }],
      output_ports: [{ name: 'result', type: 'object' }]
    },
    media_analyzer: {
      type: 'media_analyzer',
      name: 'Media Analyzer',
      description: 'Analyzes media performance',
      category: 'transform',
      icon: 'bar-chart',
      color: '#84cc16',
      config_schema: {
        type: 'object',
        properties: {
          analysis_type: { type: 'string', description: 'Analysis type' }
        }
      },
      input_ports: [{ name: 'data', type: 'object' }],
      output_ports: [{ name: 'analysis', type: 'object' }]
    }
  }

  // Load node type information when node changes
  useEffect(() => {
    if (node) {
      loadNodeInfo(node.type)
      setFormData(node.data || {})
      setValidationErrors({})
    } else {
      setNodeInfo(null)
      setFormData({})
      setValidationErrors({})
    }
  }, [node, isAuthenticated, accessToken])

  // Load node type information from API
  const loadNodeInfo = async (nodeType: string) => {
    try {
      setIsLoading(true)
      if (!isAuthenticated || !accessToken) {
        throw new Error('Not authenticated')
      }

      const response = await apiClient.get(`/api/nodes/${nodeType}`)
      setNodeInfo(response as any)
      setError(null)
    } catch (err) {
      console.error('Failed to load node info:', err)
      const fallback = fallbackNodeInfo[nodeType]
      if (fallback) {
        setNodeInfo(fallback)
        setError('Failed to load node configuration. Using local defaults.')
      } else {
        setError('Failed to load node configuration')
      }
    } finally {
      setIsLoading(false)
    }
  }

  // Handle form data changes
  const handleFieldChange = (field: string, value: any) => {
    const newFormData = { ...formData, [field]: value }
    setFormData(newFormData)
    
    // Clear validation error for this field
    if (validationErrors[field]) {
      const newErrors = { ...validationErrors }
      delete newErrors[field]
      setValidationErrors(newErrors)
    }
    
    // Update node data
    if (node) {
      onNodeDataChange(node.id, newFormData)
    }
  }

  const handleSettingsChange = (field: string, value: any) => {
    const currentSettings = formData.settings || {}
    const nextSettings = { ...currentSettings, [field]: value }
    handleFieldChange('settings', nextSettings)
  }

  // Validate form data
  const validateForm = (): boolean => {
    if (!nodeInfo || !nodeInfo.config_schema) return true

    const schema = nodeInfo.config_schema
    const errors: Record<string, string> = {}

    // Check required fields
    if (schema.required) {
      for (const field of schema.required) {
        if (!(field in formData) || formData[field] === '' || formData[field] === null) {
          errors[field] = `${field} is required`
        }
      }
    }

    // Type validation
    if (schema.properties) {
      for (const [field, fieldSchema] of Object.entries(schema.properties)) {
        if (field in formData && formData[field] !== undefined) {
          const value = formData[field]
          const fieldSchemaObj = fieldSchema as any

          // String validation
          if (fieldSchemaObj.type === 'string' && typeof value !== 'string') {
            errors[field] = `${field} must be a string`
          }

          // Number validation
          if (fieldSchemaObj.type === 'number' && typeof value !== 'number') {
            errors[field] = `${field} must be a number`
          }

          // Enum validation
          if (fieldSchemaObj.enum && !fieldSchemaObj.enum.includes(value)) {
            errors[field] = `${field} must be one of: ${fieldSchemaObj.enum.join(', ')}`
          }

          // Min/Max validation
          if (fieldSchemaObj.minimum !== undefined && value < fieldSchemaObj.minimum) {
            errors[field] = `${field} must be at least ${fieldSchemaObj.minimum}`
          }
          if (fieldSchemaObj.maximum !== undefined && value > fieldSchemaObj.maximum) {
            errors[field] = `${field} must be at most ${fieldSchemaObj.maximum}`
          }
        }
      }
    }

    setValidationErrors(errors)
    return Object.keys(errors).length === 0
  }

  // Render form field based on schema
  const renderFormField = (fieldName: string, fieldSchema: any) => {
    const value = formData[fieldName]
    const error = validationErrors[fieldName]
    const isRequired = nodeInfo?.config_schema.required?.includes(fieldName)

    switch (fieldSchema.type) {
      case 'string':
        if (fieldSchema.enum) {
          // Select dropdown for enum values
          return (
            <div key={fieldName} className="space-y-2">
              <Label htmlFor={fieldName} className="text-xs font-medium">
                {fieldName}
                {isRequired && <span className="text-destructive">*</span>}
              </Label>
              <Select
                value={value || ''}
                onValueChange={(val) => handleFieldChange(fieldName, val)}
              >
                <SelectTrigger className="h-8">
                  <SelectValue placeholder={`Select ${fieldName}`} />
                </SelectTrigger>
                <SelectContent>
                  {fieldSchema.enum.map((option: string) => (
                    <SelectItem key={option} value={option}>
                      {option}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {error && <p className="text-xs text-destructive">{error}</p>}
            </div>
          )
        } else if (fieldSchema.format === 'textarea' || fieldSchema.multiline) {
          // Textarea for long text
          return (
            <div key={fieldName} className="space-y-2">
              <Label htmlFor={fieldName} className="text-xs font-medium">
                {fieldName}
                {isRequired && <span className="text-destructive">*</span>}
              </Label>
              <Textarea
                id={fieldName}
                value={value || ''}
                onChange={(e) => handleFieldChange(fieldName, e.target.value)}
                placeholder={fieldSchema.description || `Enter ${fieldName}`}
                className="min-h-[60px] text-xs"
                rows={3}
              />
              {error && <p className="text-xs text-destructive">{error}</p>}
            </div>
          )
        } else {
          // Text input
          return (
            <div key={fieldName} className="space-y-2">
              <Label htmlFor={fieldName} className="text-xs font-medium">
                {fieldName}
                {isRequired && <span className="text-destructive">*</span>}
              </Label>
              <Input
                id={fieldName}
                value={value || ''}
                onChange={(e) => handleFieldChange(fieldName, e.target.value)}
                placeholder={fieldSchema.description || `Enter ${fieldName}`}
                className="h-8 text-xs"
              />
              {error && <p className="text-xs text-destructive">{error}</p>}
            </div>
          )
        }

      case 'number':
        return (
          <div key={fieldName} className="space-y-2">
            <Label htmlFor={fieldName} className="text-xs font-medium">
              {fieldName}
              {isRequired && <span className="text-destructive">*</span>}
            </Label>
            <Input
              id={fieldName}
              type="number"
              value={value || ''}
              onChange={(e) => handleFieldChange(fieldName, parseFloat(e.target.value) || 0)}
              placeholder={fieldSchema.description || `Enter ${fieldName}`}
              className="h-8 text-xs"
              min={fieldSchema.minimum}
              max={fieldSchema.maximum}
              step={fieldSchema.type === 'integer' ? 1 : 0.1}
            />
            {error && <p className="text-xs text-destructive">{error}</p>}
          </div>
        )

      case 'boolean':
        return (
          <div key={fieldName} className="space-y-2">
            <div className="flex items-center space-x-2">
              <Switch
                id={fieldName}
                checked={value || false}
                onCheckedChange={(checked) => handleFieldChange(fieldName, checked)}
              />
              <Label htmlFor={fieldName} className="text-xs font-medium">
                {fieldName}
                {isRequired && <span className="text-destructive">*</span>}
              </Label>
            </div>
            {error && <p className="text-xs text-destructive">{error}</p>}
          </div>
        )

      case 'array':
        if (fieldSchema.items?.type === 'string') {
          // Array of strings (tags, etc.)
          const arrayValue = value || []
          return (
            <div key={fieldName} className="space-y-2">
              <Label className="text-xs font-medium">
                {fieldName}
                {isRequired && <span className="text-destructive">*</span>}
              </Label>
              <div className="flex flex-wrap gap-1">
                {arrayValue.map((item: string, index: number) => (
                  <Badge key={index} variant="secondary" className="text-xs">
                    {item}
                    <button
                      className="ml-1 hover:text-destructive"
                      onClick={() => {
                        const newArray = arrayValue.filter((_: any, i: number) => i !== index)
                        handleFieldChange(fieldName, newArray)
                      }}
                    >
                      ×
                    </button>
                  </Badge>
                ))}
              </div>
              {error && <p className="text-xs text-destructive">{error}</p>}
            </div>
          )
        }
        break

      case 'object':
        // Object type - could be expanded recursively
        return (
          <div key={fieldName} className="space-y-2">
            <Label className="text-xs font-medium">
              {fieldName}
              {isRequired && <span className="text-destructive">*</span>}
            </Label>
            <Card className="p-2">
              <p className="text-xs text-muted-foreground">
                Object configuration (advanced)
              </p>
              <Textarea
                value={JSON.stringify(value || {}, null, 2)}
                onChange={(e) => {
                  try {
                    const parsed = JSON.parse(e.target.value)
                    handleFieldChange(fieldName, parsed)
                  } catch (err) {
                    // Invalid JSON, don't update
                  }
                }}
                className="min-h-[80px] text-xs font-mono mt-2"
                placeholder="Enter JSON configuration"
              />
            </Card>
            {error && <p className="text-xs text-destructive">{error}</p>}
          </div>
        )

      default:
        return (
          <div key={fieldName} className="space-y-2">
            <Label className="text-xs font-medium">
              {fieldName}
              {isRequired && <span className="text-destructive">*</span>}
            </Label>
            <Input
              value={value || ''}
              onChange={(e) => handleFieldChange(fieldName, e.target.value)}
              placeholder={`Enter ${fieldName}`}
              className="h-8 text-xs"
            />
            {error && <p className="text-xs text-destructive">{error}</p>}
          </div>
        )
    }
  }

  if (!node) {
    return (
      <div className={`w-80 border-l bg-muted/30 ${className}`}>
        <div className="p-4 text-center text-sm text-muted-foreground">
          <Settings className="h-8 w-8 mx-auto mb-2 opacity-50" />
          <p>Select a node to configure</p>
        </div>
      </div>
    )
  }

  if (isLoading) {
    return (
      <div className={`w-80 border-l bg-muted/30 p-4 ${className}`}>
        <div className="animate-pulse space-y-4">
          <div className="h-6 bg-muted rounded"></div>
          <div className="space-y-2">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="h-16 bg-muted rounded"></div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (error || !nodeInfo) {
    return (
      <div className={`w-80 border-l bg-muted/30 p-4 ${className}`}>
        <div className="text-center space-y-2">
          <AlertTriangle className="h-8 w-8 mx-auto text-destructive" />
          <p className="text-sm text-destructive">{error || 'Node configuration not available'}</p>
        </div>
      </div>
    )
  }

  return (
    <div className={`w-80 border-l bg-muted/30 ${className}`}>
      <div className="p-4 space-y-4 h-full overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className={`p-1 rounded bg-${nodeInfo.category}-100 text-${nodeInfo.category}-600`}>
              <Settings className="h-4 w-4" />
            </div>
            <div>
              <h3 className="text-sm font-semibold">{nodeInfo.name}</h3>
              <p className="text-xs text-muted-foreground">{nodeInfo.type}</p>
            </div>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onNodeDelete(node.id)}
            className="h-6 w-6 p-0"
          >
            <X className="h-3 w-3" />
          </Button>
        </div>

        {/* Node Info */}
        <Card className="p-3">
          <div className="space-y-2 text-xs">
            <div className="flex items-center gap-2">
              <Info className="h-3 w-3" />
              <span className="font-medium">Node ID:</span>
              <span className="font-mono text-muted-foreground">{node.id}</span>
            </div>
            <div>
              <span className="font-medium">Category:</span>
              <Badge variant="secondary" className="ml-1 text-xs">
                {nodeInfo.category}
              </Badge>
            </div>
            <div className="pt-2">
              <p className="text-muted-foreground">{nodeInfo.description}</p>
            </div>
          </div>
        </Card>

        {/* Configuration Form */}
        {nodeInfo.config_schema && nodeInfo.config_schema.properties && (
          <div className="space-y-4">
            <h4 className="text-sm font-medium">Configuration</h4>
            {Object.entries(nodeInfo.config_schema.properties).map(([fieldName, fieldSchema]) =>
              renderFormField(fieldName, fieldSchema)
            )}
          </div>
        )}

        {/* Node Settings */}
        <div className="space-y-3">
          <h4 className="text-sm font-medium">Settings</h4>
          <div className="space-y-3">
            <div className="flex items-center justify-between text-xs">
              <div>
                <p className="font-medium">Always Output Data</p>
                <p className="text-muted-foreground">Return empty output when no data.</p>
              </div>
              <Switch
                checked={formData.settings?.alwaysOutputData || false}
                onCheckedChange={(checked) => handleSettingsChange('alwaysOutputData', checked)}
              />
            </div>
            <div className="flex items-center justify-between text-xs">
              <div>
                <p className="font-medium">Execute Once</p>
                <p className="text-muted-foreground">Only run for the first item.</p>
              </div>
              <Switch
                checked={formData.settings?.executeOnce || false}
                onCheckedChange={(checked) => handleSettingsChange('executeOnce', checked)}
              />
            </div>
            <div className="flex items-center justify-between text-xs">
              <div>
                <p className="font-medium">Retry On Fail</p>
                <p className="text-muted-foreground">Retry node until it succeeds.</p>
              </div>
              <Switch
                checked={formData.settings?.retryOnFail || false}
                onCheckedChange={(checked) => handleSettingsChange('retryOnFail', checked)}
              />
            </div>
            <div className="space-y-2">
              <Label className="text-xs font-medium">On Error</Label>
              <Select
                value={formData.settings?.onError || 'stop'}
                onValueChange={(value) => handleSettingsChange('onError', value)}
              >
                <SelectTrigger className="h-8">
                  <SelectValue placeholder="Select error handling" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="stop">Stop workflow</SelectItem>
                  <SelectItem value="continue">Continue</SelectItem>
                  <SelectItem value="continue_with_error">Continue (using error output)</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>

        {/* Node Notes */}
        <div className="space-y-3">
          <h4 className="text-sm font-medium">Notes</h4>
          <Textarea
            value={formData.settings?.notes || ''}
            onChange={(event) => handleSettingsChange('notes', event.target.value)}
            placeholder="Add notes about this node"
            className="min-h-[80px] text-xs"
          />
          <div className="flex items-center justify-between text-xs">
            <div>
              <p className="font-medium">Display note in flow</p>
              <p className="text-muted-foreground">Show note as a subtitle.</p>
            </div>
            <Switch
              checked={formData.settings?.displayNote || false}
              onCheckedChange={(checked) => handleSettingsChange('displayNote', checked)}
            />
          </div>
        </div>

        {/* Port Information */}
        {(nodeInfo.input_ports.length > 0 || nodeInfo.output_ports.length > 0) && (
          <div className="space-y-3">
            <h4 className="text-sm font-medium">Connections</h4>
            
            {nodeInfo.input_ports.length > 0 && (
              <div>
                <p className="text-xs font-medium text-muted-foreground mb-1">Input Ports</p>
                <div className="space-y-1">
                  {nodeInfo.input_ports.map((port, index) => (
                    <div key={index} className="text-xs bg-muted p-2 rounded">
                      <span className="font-medium">{port.name}</span>
                      {port.type && <span className="text-muted-foreground ml-1">({port.type})</span>}
                      {port.description && <p className="text-muted-foreground text-xs mt-1">{port.description}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {nodeInfo.output_ports.length > 0 && (
              <div>
                <p className="text-xs font-medium text-muted-foreground mb-1">Output Ports</p>
                <div className="space-y-1">
                  {nodeInfo.output_ports.map((port, index) => (
                    <div key={index} className="text-xs bg-muted p-2 rounded">
                      <span className="font-medium">{port.name}</span>
                      {port.type && <span className="text-muted-foreground ml-1">({port.type})</span>}
                      {port.description && <p className="text-muted-foreground text-xs mt-1">{port.description}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Validation Status */}
        {Object.keys(validationErrors).length > 0 && (
          <Card className="p-3 border-destructive">
            <div className="flex items-center gap-2 text-xs text-destructive">
              <AlertTriangle className="h-3 w-3" />
              <span>Configuration has errors</span>
            </div>
          </Card>
        )}
        
        {Object.keys(validationErrors).length === 0 && formData && Object.keys(formData).length > 0 && (
          <Card className="p-3 border-green-500">
            <div className="flex items-center gap-2 text-xs text-green-600">
              <CheckCircle className="h-3 w-3" />
              <span>Configuration valid</span>
            </div>
          </Card>
        )}
      </div>
    </div>
  )
}
