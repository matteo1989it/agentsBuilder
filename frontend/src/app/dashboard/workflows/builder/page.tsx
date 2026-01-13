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
import {
  AgentNodeConfig,
  IfElseNodeConfig,
  MCPNodeConfig,
  GuardrailsNodeConfig,
  WhileNodeConfig,
  GenericNodeConfig,
  hasNodeConfig,
} from '@/components/workflow/node-config'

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

  const onNodeDataChange = useCallback(
    (nodeId: string, data: any) => {
      setNodes((nds) =>
        nds.map((node) =>
          node.id === nodeId ? { ...node, data: { ...node.data, ...data } } : node
        )
      )
      // Update selected node if it's the one being edited
      if (selectedNode && selectedNode.id === nodeId) {
        setSelectedNode((prev) =>
          prev ? { ...prev, data: { ...prev.data, ...data } } : null
        )
      }
    },
    [setNodes, selectedNode]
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

              {/* Basic Node Info */}
              <Card className="p-3">
                <div className="space-y-2 text-xs">
                  <div>
                    <span className="font-medium">ID:</span>{' '}
                    <span className="text-muted-foreground font-mono">
                      {selectedNode.id}
                    </span>
                  </div>
                  <div>
                    <span className="font-medium">Type:</span>{' '}
                    <span className="text-muted-foreground">
                      {selectedNode.type}
                    </span>
                  </div>
                </div>
              </Card>

              {/* Render appropriate configuration component */}
              {hasNodeConfig(selectedNode.type || '') ? (
                <>
                  {selectedNode.type === 'agent' && (
                    <AgentNodeConfig
                      nodeId={selectedNode.id}
                      data={selectedNode.data}
                      onChange={onNodeDataChange}
                    />
                  )}
                  {selectedNode.type === 'ifelse' && (
                    <IfElseNodeConfig
                      nodeId={selectedNode.id}
                      data={selectedNode.data}
                      onChange={onNodeDataChange}
                    />
                  )}
                  {selectedNode.type === 'mcp' && (
                    <MCPNodeConfig
                      nodeId={selectedNode.id}
                      data={selectedNode.data}
                      onChange={onNodeDataChange}
                    />
                  )}
                  {selectedNode.type === 'guardrails' && (
                    <GuardrailsNodeConfig
                      nodeId={selectedNode.id}
                      data={selectedNode.data}
                      onChange={onNodeDataChange}
                    />
                  )}
                  {selectedNode.type === 'while' && (
                    <WhileNodeConfig
                      nodeId={selectedNode.id}
                      data={selectedNode.data}
                      onChange={onNodeDataChange}
                    />
                  )}
                  {(selectedNode.type === 'setstate' ||
                    selectedNode.type === 'transform' ||
                    selectedNode.type === 'filesearch' ||
                    selectedNode.type === 'classify' ||
                    selectedNode.type === 'userapproval' ||
                    selectedNode.type === 'note') && (
                    <GenericNodeConfig
                      nodeId={selectedNode.id}
                      nodeType={selectedNode.type}
                      data={selectedNode.data}
                      onChange={onNodeDataChange}
                    />
                  )}
                </>
              ) : (
                <Card className="p-4">
                  <p className="text-sm text-muted-foreground text-center">
                    {selectedNode.type === 'start'
                      ? 'Start node has no configuration'
                      : selectedNode.type === 'end'
                      ? 'End node has no configuration'
                      : 'No configuration available for this node type'}
                  </p>
                </Card>
              )}

              <div className="text-xs text-muted-foreground bg-muted p-3 rounded-md">
                <p className="font-medium mb-2">Quick tips:</p>
                <ul className="space-y-1">
                  <li>• Drag nodes to reposition</li>
                  <li>• Drag from handles to connect</li>
                  <li>• Configure then save changes</li>
                  <li>• Delete with toolbar button</li>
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
