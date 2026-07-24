/**
 * Custom Workflow Builder Page
 * 
 * Replaces the React Flow-based workflow builder with a custom
 * HTML5 Canvas implementation that integrates with the node factory system.
 */

'use client'

import { useCallback, useState, useEffect } from 'react'
import { useSearchParams, useRouter } from 'next/navigation'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import {
  Save,
  Upload,
  Download,
  Trash2,
  Loader2,
  CheckCircle,
  ArrowLeft,
  Play,
  Settings,
  Eye,
  EyeOff,
  Zap
} from 'lucide-react'
import Link from 'next/link'
import { apiClient } from '@/lib/api'
import type { Workflow } from '@/types'

// Import custom canvas components
import { CustomWorkflowCanvas, CanvasNode, CanvasEdge } from '@/components/workflow/canvas/CustomWorkflowCanvas'
import { NodePalette } from '@/components/workflow/canvas/NodePalette'
import { NodeConfigPanel } from '@/components/workflow/canvas/NodeConfigPanel'
import { NodeTestPanel } from '@/components/workflow/canvas/NodeTestPanel'
import { SaveWorkflowDialog } from '@/components/workflow/SaveWorkflowDialog'
import { TestWorkflowDialog } from '@/components/workflow/TestWorkflowDialog'

// Convert backend workflow to canvas format
const convertWorkflowToCanvas = (workflow: Workflow): { nodes: CanvasNode[], edges: CanvasEdge[] } => {
  const nodes: CanvasNode[] = workflow.nodes.map((node: any) => ({
    id: node.id,
    type: node.type,
    x: node.position.x,
    y: node.position.y,
    width: 180,
    height: 80,
    data: node.data || { label: node.type },
    inputs: [],
    outputs: [],
    selected: false
  }))

  const edges: CanvasEdge[] = workflow.edges.map((edge: any) => ({
    id: edge.id,
    sourceNode: edge.source,
    sourcePort: edge.sourceHandle || 'output',
    targetNode: edge.target,
    targetPort: edge.targetHandle || 'input'
  }))

  return { nodes, edges }
}

// Convert canvas format to backend workflow
const convertCanvasToWorkflow = (nodes: CanvasNode[], edges: CanvasEdge[], name: string, description: string) => {
  const workflowNodes = nodes.map(node => ({
    id: node.id,
    type: node.type,
    data: node.data,
    position: { x: node.x, y: node.y }
  }))

  const workflowEdges = edges.map(edge => ({
    id: edge.id,
    source: edge.sourceNode,
    target: edge.targetNode,
    sourceHandle: edge.sourcePort,
    targetHandle: edge.targetPort
  }))

  return {
    name,
    description,
    nodes: workflowNodes,
    edges: workflowEdges
  }
}

const initialCanvasState = {
  nodes: [] as CanvasNode[],
  edges: [] as CanvasEdge[]
}

export default function CustomWorkflowBuilderPage() {
  const searchParams = useSearchParams()
  const router = useRouter()
  const queryClient = useQueryClient()
  const workflowId = searchParams.get('id')

  const [canvasState, setCanvasState] = useState(initialCanvasState)
  const [selectedNode, setSelectedNode] = useState<CanvasNode | null>(null)
  const [showPalette, setShowPalette] = useState(true)
  const [showConfig, setShowConfig] = useState(true)
  const [showTestPanel, setShowTestPanel] = useState(false)
  const [showSaveDialog, setShowSaveDialog] = useState(false)
  const [showTestDialog, setShowTestDialog] = useState(false)
  const [workflowName, setWorkflowName] = useState('')
  const [workflowDescription, setWorkflowDescription] = useState('')
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false)

  // Load workflow if ID is provided
  const { data: workflow, isLoading: isLoadingWorkflow } = useQuery({
    queryKey: ['workflow', workflowId],
    queryFn: () => apiClient.getWorkflow(workflowId!),
    enabled: !!workflowId,
  })

  // Load workflow data into canvas
  useEffect(() => {
    if (workflow) {
      const { nodes, edges } = convertWorkflowToCanvas(workflow)
      setCanvasState({ nodes, edges })
      setWorkflowName(workflow.name)
      setWorkflowDescription(workflow.description)
      setHasUnsavedChanges(false)
    }
  }, [workflow])

  // Track unsaved changes
  useEffect(() => {
    if (workflow) {
      setHasUnsavedChanges(true)
    }
  }, [canvasState])

  // Create workflow mutation
  const createMutation = useMutation({
    mutationFn: (data: { name: string; description: string }) => {
      const workflowData = convertCanvasToWorkflow(
        canvasState.nodes,
        canvasState.edges,
        data.name,
        data.description
      )
      return apiClient.createWorkflow(workflowData)
    },
    onSuccess: (data) => {
      setShowSaveDialog(false)
      setHasUnsavedChanges(false)
      setWorkflowName(data.name)
      setWorkflowDescription(data.description)
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
      router.push(`/dashboard/workflows/builder?id=${data._id}`)
    },
  })

  // Update workflow mutation
  const updateMutation = useMutation({
    mutationFn: (data: { name: string; description: string }) => {
      const workflowData = convertCanvasToWorkflow(
        canvasState.nodes,
        canvasState.edges,
        data.name,
        data.description
      )
      return apiClient.updateWorkflow(workflowId!, workflowData)
    },
    onSuccess: (data) => {
      setShowSaveDialog(false)
      setHasUnsavedChanges(false)
      setWorkflowName(data.name)
      setWorkflowDescription(data.description)
      queryClient.invalidateQueries({ queryKey: ['workflow', workflowId] })
      queryClient.invalidateQueries({ queryKey: ['workflows'] })
    },
  })

  // Validate workflow mutation
  const validateMutation = useMutation({
    mutationFn: () => apiClient.validateWorkflow(workflowId!),
  })

  // Handle canvas state changes
  const handleNodesChange = useCallback((nodes: CanvasNode[]) => {
    setCanvasState(prev => ({ ...prev, nodes }))
  }, [])

  const handleEdgesChange = useCallback((edges: CanvasEdge[]) => {
    setCanvasState(prev => ({ ...prev, edges }))
  }, [])

  // Handle node selection
  const handleNodeSelect = useCallback((nodeId: string | null) => {
    const node = nodeId ? canvasState.nodes.find(n => n.id === nodeId) || null : null
    setSelectedNode(node)
    setShowConfig(Boolean(node) && !showTestPanel)
    setShowTestPanel(false)
  }, [canvasState.nodes, showTestPanel])

  // Handle node addition
  const handleNodeAdd = useCallback((nodeType: string, x: number, y: number) => {
    const newNode: CanvasNode = {
      id: `${nodeType}-${Date.now()}`,
      type: nodeType,
      x: x - 90, // Center the node
      y: y - 40,
      width: 180,
      height: 80,
      data: { label: nodeType.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase()) },
      inputs: [],
      outputs: [],
      selected: false
    }

    setCanvasState(prev => ({
      ...prev,
      nodes: [...prev.nodes, newNode]
    }))
  }, [])

  // Handle node data changes
  const handleNodeDataChange = useCallback((nodeId: string, data: Record<string, any>) => {
    setCanvasState(prev => ({
      ...prev,
      nodes: prev.nodes.map(node =>
        node.id === nodeId ? { ...node, data: { ...node.data, ...data } } : node
      )
    }))

    if (selectedNode && selectedNode.id === nodeId) {
      setSelectedNode(prev => prev ? { ...prev, data: { ...prev.data, ...data } } : null)
    }
  }, [selectedNode])

  // Handle node deletion
  const handleNodeDelete = useCallback((nodeId: string) => {
    if (nodeId === 'start') return // Don't allow deleting start node

    setCanvasState(prev => ({
      ...prev,
      nodes: prev.nodes.filter(node => node.id !== nodeId),
      edges: prev.edges.filter(edge => 
        edge.sourceNode !== nodeId && edge.targetNode !== nodeId
      )
    }))

    if (selectedNode && selectedNode.id === nodeId) {
      setSelectedNode(null)
      setShowConfig(false)
      setShowTestPanel(false)
    }
  }, [selectedNode])

  // Handle workflow clearing
  const handleClearWorkflow = useCallback(() => {
    if (confirm('Are you sure you want to clear entire workflow?')) {
      setCanvasState(initialCanvasState)
      setSelectedNode(null)
      setShowConfig(false)
      setShowTestPanel(false)
    }
  }, [])

  // Handle JSON export
  const handleExportJSON = useCallback(() => {
    const workflow = {
      name: workflowName || 'Untitled Workflow',
      description: workflowDescription || '',
      nodes: canvasState.nodes,
      edges: canvasState.edges,
    }
    const blob = new Blob([JSON.stringify(workflow, null, 2)], {
      type: 'application/json',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${workflowName || 'workflow'}-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }, [canvasState, workflowName, workflowDescription])

  // Handle JSON import
  const handleImportJSON = useCallback((event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      const reader = new FileReader()
      reader.onload = (e) => {
        try {
          const workflow = JSON.parse(e.target?.result as string)
          if (workflow.nodes && workflow.edges) {
            setCanvasState({ nodes: workflow.nodes, edges: workflow.edges })
            if (workflow.name) setWorkflowName(workflow.name)
            if (workflow.description) setWorkflowDescription(workflow.description)
          } else {
            alert('Invalid workflow format. Missing nodes or edges.')
          }
        } catch (error) {
          alert('Failed to load workflow. Invalid JSON format.')
        }
      }
      reader.readAsText(file)
    }
    event.target.value = ''
  }, [])

  // Handle save
  const handleSave = (name: string, description: string) => {
    if (workflowId) {
      updateMutation.mutate({ name, description })
    } else {
      createMutation.mutate({ name, description })
    }
  }

  // Handle validation
  const handleValidate = async () => {
    if (!workflowId) {
      alert('Please save the workflow first before validating.')
      return
    }

    try {
      const result = await validateMutation.mutateAsync()

      if (result.valid) {
        alert('✓ Workflow is valid!\n\n' +
          (result.warnings.length > 0
            ? `Warnings:\n${result.warnings.map(w => `• ${w}`).join('\n')}`
            : 'No warnings.'))
      } else {
        alert('✗ Validation failed:\n\n' +
          `Errors:\n${result.errors.map(e => `• ${e}`).join('\n')}\n\n` +
          (result.warnings.length > 0
            ? `Warnings:\n${result.warnings.map(w => `• ${w}`).join('\n')}`
            : ''))
      }
    } catch (error) {
      alert('Failed to validate workflow. Please try again.')
    }
  }

  if (isLoadingWorkflow) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin mx-auto" />
          <p className="text-muted-foreground">Loading workflow...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b">
        <div className="flex items-center gap-4">
          <Link href="/dashboard/workflows">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="h-4 w-4 mr-2" />
              Back
            </Button>
          </Link>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold">
                {workflowName || 'New Workflow'}
              </h1>
              {hasUnsavedChanges && (
                <span className="text-xs text-muted-foreground">(unsaved changes)</span>
              )}
            </div>
            <p className="text-sm text-muted-foreground">
              {workflowDescription || 'Design workflows with custom canvas builder'}
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          {workflowId && (
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowTestDialog(true)}
              >
                <Play className="h-4 w-4 mr-2" />
                Test
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleValidate}
                disabled={validateMutation.isPending}
              >
                {validateMutation.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <CheckCircle className="h-4 w-4 mr-2" />
                )}
                Validate
              </Button>
            </>
          )}
          <label htmlFor="import-workflow">
            <Button variant="outline" size="sm" asChild>
              <span>
                <Upload className="h-4 w-4 mr-2" />
                Import
              </span>
            </Button>
          </label>
          <input
            id="import-workflow"
            type="file"
            accept=".json"
            className="hidden"
            onChange={handleImportJSON}
          />
          <Button variant="outline" size="sm" onClick={handleExportJSON}>
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
          <Button variant="outline" size="sm" onClick={handleClearWorkflow}>
            <Trash2 className="h-4 w-4 mr-2" />
            Clear
          </Button>
          <Button
            size="sm"
            onClick={() => setShowSaveDialog(true)}
            disabled={createMutation.isPending || updateMutation.isPending}
          >
            {createMutation.isPending || updateMutation.isPending ? (
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
            ) : (
              <Save className="h-4 w-4 mr-2" />
            )}
            {workflowId ? 'Save' : 'Save As...'}
          </Button>
        </div>
      </div>

      {/* Toolbar */}
      <div className="flex items-center justify-between px-4 py-2 border-b bg-muted/30">
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowPalette(!showPalette)}
          >
            {showPalette ? <EyeOff className="h-4 w-4 mr-2" /> : <Eye className="h-4 w-4 mr-2" />}
            {showPalette ? 'Hide' : 'Show'} Palette
          </Button>
          {selectedNode && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowConfig(!showConfig)}
            >
              {showConfig ? <EyeOff className="h-4 w-4 mr-2" /> : <Eye className="h-4 w-4 mr-2" />}
              {showConfig ? 'Hide' : 'Show'} Config
            </Button>
          )}
          {selectedNode && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                setShowConfig(false)
                setShowTestPanel(!showTestPanel)
              }}
              className={showTestPanel ? 'bg-primary text-primary-foreground' : ''}
            >
              <Zap className="h-4 w-4 mr-2" />
              {showTestPanel ? 'Testing' : 'Test'}
            </Button>
          )}
        </div>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <span>Nodes: {canvasState.nodes.length}</span>
          <span>•</span>
          <span>Edges: {canvasState.edges.length}</span>
          <span>•</span>
          <span>Selected: {selectedNode ? selectedNode.type : 'None'}</span>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex">
        {/* Node Palette */}
        {showPalette && (
          <NodePalette
            onAddNode={handleNodeAdd}
          />
        )}

        {/* Canvas */}
        <div className="flex-1 relative">
          <CustomWorkflowCanvas
            nodes={canvasState.nodes}
            edges={canvasState.edges}
            onNodesChange={handleNodesChange}
            onEdgesChange={handleEdgesChange}
            onNodeSelect={handleNodeSelect}
            onNodeAdd={handleNodeAdd}
          />

          {/* Instructions */}
          {canvasState.nodes.length === 0 && canvasState.edges.length === 0 && (
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
              <Card className="p-6 max-w-md pointer-events-auto">
                <h3 className="text-lg font-semibold mb-2">
                  Custom Canvas Workflow Builder
                </h3>
                <p className="text-sm text-muted-foreground mb-4">
                  This is the new custom canvas-based workflow builder. 
                  Drag nodes from the palette to build your workflow.
                </p>
                <ul className="text-sm text-muted-foreground space-y-2 list-disc list-inside">
                  <li>Click and drag to pan the canvas</li>
                  <li>Use zoom controls or mouse wheel to zoom</li>
                  <li>Double-click to add nodes</li>
                  <li>Click nodes to select and configure</li>
                  <li>Drag from ports to create connections</li>
                </ul>
              </Card>
            </div>
          )}
        </div>

        {/* Node Configuration Panel */}
        {showConfig && selectedNode && (
          <NodeConfigPanel
            node={selectedNode}
            onNodeDataChange={handleNodeDataChange}
            onNodeDelete={handleNodeDelete}
          />
        )}

        {/* Node Test Panel */}
        {showTestPanel && selectedNode && (
          <NodeTestPanel
            node={selectedNode}
            onNodeDelete={handleNodeDelete}
            onNodeDeactivate={(nodeId, deactivated) => {
              setCanvasState(prev => ({
                ...prev,
                nodes: prev.nodes.map(node =>
                  node.id === nodeId ? { ...node, data: { ...node.data, deactivated } } : node
                )
              }))
            }}
          />
        )}
      </div>

      {/* Save Dialog */}
      {showSaveDialog && (
        <SaveWorkflowDialog
          currentName={workflowName}
          currentDescription={workflowDescription}
          isSaving={createMutation.isPending || updateMutation.isPending}
          onSave={handleSave}
          onCancel={() => setShowSaveDialog(false)}
        />
      )}

      {/* Test Dialog */}
      {workflowId && (
        <TestWorkflowDialog
          workflowId={workflowId}
          workflowName={workflowName || 'Workflow'}
          isOpen={showTestDialog}
          onClose={() => setShowTestDialog(false)}
        />
      )}
    </div>
  )
}
