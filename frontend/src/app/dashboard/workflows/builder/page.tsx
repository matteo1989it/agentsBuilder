'use client'

/**
 * Workflow Builder Page
 *
 * Visual workflow editor using React Flow for creating multi-agent workflows.
 *
 * Features:
 * - Drag-and-drop node creation
 * - Visual connections between nodes
 * - Node configuration
 * - Save/load workflows
 * - JSON import/export
 */

import { useCallback, useState } from 'react'
import ReactFlow, {
  MiniMap,
  Controls,
  Background,
  useNodesState,
  useEdgesState,
  addEdge,
  Connection,
  Edge,
  Node,
  BackgroundVariant,
  Panel,
} from 'reactflow'
import 'reactflow/dist/style.css'

import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import {
  Save,
  Upload,
  Download,
  Play,
  Trash2,
  Settings,
  Plus,
} from 'lucide-react'

// Import custom node components
import { nodeTypes } from '@/components/workflow/nodes'
import { NodePalette } from '@/components/workflow/node-palette'

const initialNodes: Node[] = [
  {
    id: 'start',
    type: 'start',
    data: { label: 'Start' },
    position: { x: 250, y: 50 },
  },
]

const initialEdges: Edge[] = []

export default function WorkflowBuilderPage() {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges)
  const [selectedNode, setSelectedNode] = useState<Node | null>(null)
  const [showPalette, setShowPalette] = useState(true)

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  )

  const onNodeClick = useCallback(
    (_event: React.MouseEvent, node: Node) => {
      setSelectedNode(node)
    },
    []
  )

  const onAddNode = useCallback(
    (nodeType: string) => {
      const newNode: Node = {
        id: `${nodeType}-${Date.now()}`,
        type: nodeType,
        data: { label: nodeType.charAt(0).toUpperCase() + nodeType.slice(1) },
        position: {
          x: Math.random() * 500 + 100,
          y: Math.random() * 500 + 100,
        },
      }
      setNodes((nds) => [...nds, newNode])
    },
    [setNodes]
  )

  const onDeleteNode = useCallback(() => {
    if (selectedNode && selectedNode.id !== 'start') {
      setNodes((nds) => nds.filter((node) => node.id !== selectedNode.id))
      setEdges((eds) =>
        eds.filter(
          (edge) =>
            edge.source !== selectedNode.id && edge.target !== selectedNode.id
        )
      )
      setSelectedNode(null)
    }
  }, [selectedNode, setNodes, setEdges])

  const onClearWorkflow = useCallback(() => {
    if (confirm('Are you sure you want to clear the entire workflow?')) {
      setNodes(initialNodes)
      setEdges(initialEdges)
      setSelectedNode(null)
    }
  }, [setNodes, setEdges])

  const onSaveWorkflow = useCallback(() => {
    const workflow = {
      nodes,
      edges,
    }
    const blob = new Blob([JSON.stringify(workflow, null, 2)], {
      type: 'application/json',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `workflow-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }, [nodes, edges])

  const onLoadWorkflow = useCallback(
    (event: React.ChangeEvent<HTMLInputElement>) => {
      const file = event.target.files?.[0]
      if (file) {
        const reader = new FileReader()
        reader.onload = (e) => {
          try {
            const workflow = JSON.parse(e.target?.result as string)
            setNodes(workflow.nodes || [])
            setEdges(workflow.edges || [])
          } catch (error) {
            alert('Failed to load workflow. Invalid JSON format.')
          }
        }
        reader.readAsText(file)
      }
    },
    [setNodes, setEdges]
  )

  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b">
        <div>
          <h1 className="text-2xl font-bold">Workflow Builder</h1>
          <p className="text-sm text-muted-foreground">
            Design multi-agent workflows visually
          </p>
        </div>
        <div className="flex gap-2">
          <label htmlFor="load-workflow">
            <Button variant="outline" size="sm" asChild>
              <span>
                <Upload className="h-4 w-4 mr-2" />
                Load
              </span>
            </Button>
          </label>
          <input
            id="load-workflow"
            type="file"
            accept=".json"
            className="hidden"
            onChange={onLoadWorkflow}
          />
          <Button variant="outline" size="sm" onClick={onSaveWorkflow}>
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
          <Button variant="outline" size="sm" onClick={onClearWorkflow}>
            <Trash2 className="h-4 w-4 mr-2" />
            Clear
          </Button>
          <Button size="sm">
            <Save className="h-4 w-4 mr-2" />
            Save Workflow
          </Button>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex">
        {/* Node Palette */}
        {showPalette && (
          <div className="w-64 border-r bg-muted/30 p-4 overflow-y-auto">
            <NodePalette onAddNode={onAddNode} />
          </div>
        )}

        {/* Canvas */}
        <div className="flex-1 relative">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={onNodeClick}
            nodeTypes={nodeTypes}
            fitView
            className="bg-background"
          >
            <Background variant={BackgroundVariant.Dots} gap={12} size={1} />
            <Controls />
            <MiniMap />

            {/* Floating Toolbar */}
            <Panel position="top-left" className="space-x-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowPalette(!showPalette)}
              >
                {showPalette ? 'Hide' : 'Show'} Palette
              </Button>
              {selectedNode && selectedNode.id !== 'start' && (
                <Button
                  variant="destructive"
                  size="sm"
                  onClick={onDeleteNode}
                >
                  <Trash2 className="h-4 w-4 mr-2" />
                  Delete Node
                </Button>
              )}
            </Panel>
          </ReactFlow>
        </div>

        {/* Node Configuration Panel */}
        {selectedNode && (
          <div className="w-80 border-l p-4 overflow-y-auto bg-muted/30">
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-semibold">Node Configuration</h3>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setSelectedNode(null)}
                >
                  ×
                </Button>
              </div>

              <Card className="p-4">
                <div className="space-y-3">
                  <div>
                    <label className="text-sm font-medium">Node ID</label>
                    <p className="text-sm text-muted-foreground">
                      {selectedNode.id}
                    </p>
                  </div>
                  <div>
                    <label className="text-sm font-medium">Node Type</label>
                    <p className="text-sm text-muted-foreground">
                      {selectedNode.type}
                    </p>
                  </div>
                  <div>
                    <label className="text-sm font-medium">Label</label>
                    <p className="text-sm text-muted-foreground">
                      {selectedNode.data.label}
                    </p>
                  </div>
                </div>
              </Card>

              <div className="text-sm text-muted-foreground">
                <p className="mb-2">Available actions:</p>
                <ul className="list-disc list-inside space-y-1">
                  <li>Drag to reposition</li>
                  <li>Click and drag from handles to connect</li>
                  <li>Click to select and configure</li>
                  <li>Delete with the button above</li>
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Instructions */}
      {nodes.length === 1 && edges.length === 0 && (
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
          <Card className="p-6 max-w-md pointer-events-auto">
            <h3 className="text-lg font-semibold mb-2">
              Get Started with Workflows
            </h3>
            <p className="text-sm text-muted-foreground mb-4">
              Drag nodes from the palette on the left to build your workflow.
              Connect nodes by dragging from the output handle (right) to the
              input handle (left) of another node.
            </p>
            <ul className="text-sm text-muted-foreground space-y-2 list-disc list-inside">
              <li>Use Agent nodes to add AI processing steps</li>
              <li>Add Guardrails for safety checks</li>
              <li>Use If/Else for conditional branching</li>
              <li>Add MCP nodes to call external tools</li>
            </ul>
          </Card>
        </div>
      )}
    </div>
  )
}
