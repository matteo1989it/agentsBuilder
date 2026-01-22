/**
 * Custom Canvas Workflow Builder
 * 
 * Replaces React Flow with a custom HTML5 Canvas implementation
 * that provides better control and extensibility for the node-based
 * automation platform.
 */

import React, { useRef, useEffect, useState, useCallback } from 'react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { 
  ZoomIn, 
  ZoomOut, 
  Maximize, 
  Download, 
  Upload,
  Trash2,
  Play,
  Save,
  MoreHorizontal,
  Plus,
  Copy,
  Pin,
  Edit2,
  Power
} from 'lucide-react'

// Types for the custom canvas system
export interface CanvasNode {
  id: string
  type: string
  x: number
  y: number
  width: number
  height: number
  data: Record<string, any>
  inputs: CanvasPort[]
  outputs: CanvasPort[]
  selected?: boolean
}

export interface CanvasPort {
  id: string
  name: string
  type: 'input' | 'output'
  x: number
  y: number
  dataType?: string
}

export interface CanvasEdge {
  id: string
  sourceNode: string
  sourcePort: string
  targetNode: string
  targetPort: string
  path?: string
}

export interface CanvasViewport {
  x: number
  y: number
  zoom: number
}

export interface CanvasState {
  nodes: CanvasNode[]
  edges: CanvasEdge[]
  viewport: CanvasViewport
  selectedNode: string | null
  selectedEdge: string | null
  isDragging: boolean
  isConnecting: boolean
  connectionStart: { nodeId: string; portId: string } | null
  mousePos: { x: number; y: number }
}

interface CustomWorkflowCanvasProps {
  nodes: CanvasNode[]
  edges: CanvasEdge[]
  onNodesChange: (nodes: CanvasNode[]) => void
  onEdgesChange: (edges: CanvasEdge[]) => void
  onNodeSelect: (nodeId: string | null) => void
  onNodeAdd: (nodeType: string, x: number, y: number) => void
  className?: string
}

export const CustomWorkflowCanvas: React.FC<CustomWorkflowCanvasProps> = ({
  nodes,
  edges,
  onNodesChange,
  onEdgesChange,
  onNodeSelect,
  onNodeAdd,
  className = ""
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)
  const [hoveredNodeId, setHoveredNodeId] = useState<string | null>(null)
  const [hoveredEdgeId, setHoveredEdgeId] = useState<string | null>(null)
  const [contextMenu, setContextMenu] = useState<{ nodeId: string; x: number; y: number } | null>(null)
  const [clipboardNode, setClipboardNode] = useState<CanvasNode | null>(null)
  const [connectionTarget, setConnectionTarget] = useState<{ nodeId: string; portId: string } | null>(null)
  const [canvasState, setCanvasState] = useState<CanvasState>({
    nodes: [],
    edges: [],
    viewport: { x: 0, y: 0, zoom: 1 },
    selectedNode: null,
    selectedEdge: null,
    isDragging: false,
    isConnecting: false,
    connectionStart: null,
    mousePos: { x: 0, y: 0 }
  })

  // Node rendering configuration
  const nodeConfig = {
    padding: 16,
    portSize: 8,
    cornerRadius: 8,
    headerHeight: 40,
    colors: {
      trigger: '#10b981',
      action: '#3b82f6',
      control: '#8b5cf6',
      transform: '#84cc16',
      integration: '#f59e0b',
      ai: '#ec4899',
      utility: '#6b7280',
      selected: '#0ea5e9',
      hover: '#fbbf24'
    }
  }

  // Update canvas state when props change
  useEffect(() => {
    setCanvasState(prev => ({
      ...prev,
      nodes: nodes.map(node => ({
        ...node,
        width: 180,
        height: 80,
        inputs: generateNodePorts(node.type, 'input'),
        outputs: generateNodePorts(node.type, 'output')
      })),
      edges: edges
    }))
  }, [nodes, edges])

  // Generate ports for nodes based on type
  const generateNodePorts = (nodeType: string, portType: 'input' | 'output'): CanvasPort[] => {
    const portConfigs: Record<string, { inputs: string[], outputs: string[] }> = {
      start_trigger: { inputs: [], outputs: ['output'] },
      webhook_trigger: { inputs: ['webhook_data'], outputs: ['trigger_data'] },
      agent_action: { inputs: ['message', 'context'], outputs: ['response', 'metadata'] },
      script_execution: { inputs: ['input_data', 'environment'], outputs: ['stdout', 'stderr', 'exit_code'] },
      content_generator: { inputs: ['prompt'], outputs: ['content'] },
      social_publisher: { inputs: ['content'], outputs: ['result'] },
      media_analyzer: { inputs: ['data'], outputs: ['analysis'] }
    }

    const config = portConfigs[nodeType] || { inputs: ['input'], outputs: ['output'] }
    const ports = portType === 'input' ? config.inputs : config.outputs

    return ports.map((name, index) => ({
      id: `${portType}_${name}`,
      name,
      type: portType,
      x: 0, // Will be calculated during rendering
      y: 0  // Will be calculated during rendering
    }))
  }

  // Convert screen coordinates to canvas coordinates
  const screenToCanvas = useCallback((screenX: number, screenY: number) => {
    const canvas = canvasRef.current
    if (!canvas) return { x: 0, y: 0 }

    const rect = canvas.getBoundingClientRect()
    const x = (screenX - rect.left - canvasState.viewport.x) / canvasState.viewport.zoom
    const y = (screenY - rect.top - canvasState.viewport.y) / canvasState.viewport.zoom

    return { x, y }
  }, [canvasState.viewport])

  const screenToContainer = useCallback((screenX: number, screenY: number) => {
    const canvas = canvasRef.current
    if (!canvas) return { x: 0, y: 0 }

    const rect = canvas.getBoundingClientRect()
    return { x: screenX - rect.left, y: screenY - rect.top }
  }, [])

  // Convert canvas coordinates to screen coordinates
  const canvasToScreen = useCallback((canvasX: number, canvasY: number) => {
    const canvas = canvasRef.current
    if (!canvas) return { x: 0, y: 0 }

    const rect = canvas.getBoundingClientRect()
    const x = canvasX * canvasState.viewport.zoom + canvasState.viewport.x + rect.left
    const y = canvasY * canvasState.viewport.zoom + canvasState.viewport.y + rect.top

    return { x, y }
  }, [canvasState.viewport])

  const getNodeOverlayPosition = useCallback((node: CanvasNode) => {
    const container = containerRef.current
    if (!container) return { x: 0, y: 0 }

    const { zoom, x: viewX, y: viewY } = canvasState.viewport
    const left = node.x * zoom + viewX + node.width * zoom + 8
    const top = node.y * zoom + viewY - 12

    return { x: left, y: top }
  }, [canvasState.viewport])

  // Check if a point is inside a node
  const isPointInNode = useCallback((x: number, y: number, node: CanvasNode) => {
    return x >= node.x && x <= node.x + node.width &&
           y >= node.y && y <= node.y + node.height
  }, [])

  const getNodeAtPoint = useCallback((screenX: number, screenY: number) => {
    const canvasPos = screenToCanvas(screenX, screenY)
    return canvasState.nodes.find((node) => isPointInNode(canvasPos.x, canvasPos.y, node)) || null
  }, [canvasState.nodes, screenToCanvas, isPointInNode])

  const distanceToSegment = useCallback((px: number, py: number, x1: number, y1: number, x2: number, y2: number) => {
    const dx = x2 - x1
    const dy = y2 - y1
    if (dx === 0 && dy === 0) return Math.hypot(px - x1, py - y1)

    const t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
    const clamped = Math.max(0, Math.min(1, t))
    const projX = x1 + clamped * dx
    const projY = y1 + clamped * dy
    return Math.hypot(px - projX, py - projY)
  }, [])

  const getEdgeAtPoint = useCallback((screenX: number, screenY: number) => {
    const canvasPos = screenToCanvas(screenX, screenY)
    const threshold = 12 / canvasState.viewport.zoom

    for (const edge of canvasState.edges) {
      const sourceNode = canvasState.nodes.find((node) => node.id === edge.sourceNode)
      const targetNode = canvasState.nodes.find((node) => node.id === edge.targetNode)
      if (!sourceNode || !targetNode) continue

      const x1 = sourceNode.x + sourceNode.width
      const y1 = sourceNode.y + sourceNode.height / 2
      const x2 = targetNode.x
      const y2 = targetNode.y + targetNode.height / 2

      if (distanceToSegment(canvasPos.x, canvasPos.y, x1, y1, x2, y2) <= threshold) {
        return edge.id
      }
    }

    return null
  }, [canvasState.edges, canvasState.nodes, canvasState.viewport.zoom, distanceToSegment, screenToCanvas])

  // Check if a point is near a port
  const getPortAtPoint = useCallback((x: number, y: number) => {
    for (const node of canvasState.nodes) {
      // Check input ports
      for (const port of node.inputs) {
        const portScreen = canvasToScreen(node.x, node.y + node.height / 2)
        const distance = Math.sqrt(Math.pow(x - portScreen.x, 2) + Math.pow(y - portScreen.y, 2))
        if (distance <= nodeConfig.portSize * 2) {
          return { nodeId: node.id, portId: port.id, port }
        }
      }
      // Check output ports
      for (const port of node.outputs) {
        const portScreen = canvasToScreen(node.x + node.width, node.y + node.height / 2)
        const distance = Math.sqrt(Math.pow(x - portScreen.x, 2) + Math.pow(y - portScreen.y, 2))
        if (distance <= nodeConfig.portSize * 2) {
          return { nodeId: node.id, portId: port.id, port }
        }
      }
    }
    return null
  }, [canvasState.nodes, canvasToScreen])

  // Handle mouse events
  const handleMouseDown = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current
    if (!canvas) return

    setContextMenu(null)
    setHoveredEdgeId(null)

    const rect = canvas.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top

    // Check for port clicks (for creating connections)
    const port = getPortAtPoint(e.clientX, e.clientY)
    if (port && port.port.type === 'output') {
      setCanvasState(prev => ({
        ...prev,
        isConnecting: true,
        connectionStart: { nodeId: port.nodeId, portId: port.portId }
      }))
      return
    }

    // Check for edge clicks
    const edgeId = getEdgeAtPoint(e.clientX, e.clientY)
    if (edgeId) {
      setCanvasState(prev => ({
        ...prev,
        selectedEdge: edgeId,
        selectedNode: null
      }))
      onNodeSelect(null)
      return
    }

    // Check for node clicks
    const canvasPos = screenToCanvas(e.clientX, e.clientY)
    let clickedNode: CanvasNode | null = null

    for (const node of canvasState.nodes) {
      if (isPointInNode(canvasPos.x, canvasPos.y, node)) {
        clickedNode = node
        break
      }
    }

    if (clickedNode) {
      // Select node
      setCanvasState(prev => ({
        ...prev,
        selectedNode: clickedNode.id,
        selectedEdge: null,
        isDragging: true,
        mousePos: { x: e.clientX, y: e.clientY }
      }))
      onNodeSelect(clickedNode.id)
    } else {
      // Start viewport drag
      setCanvasState(prev => ({
        ...prev,
        selectedNode: null,
        selectedEdge: null,
        isDragging: true,
        mousePos: { x: e.clientX, y: e.clientY }
      }))
      onNodeSelect(null)
    }
  }, [screenToCanvas, isPointInNode, getPortAtPoint, onNodeSelect])

  const handleMouseMove = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current
    if (!canvas) return

    if (!canvasState.isDragging && !canvasState.isConnecting) {
      const hoveredNode = getNodeAtPoint(e.clientX, e.clientY)
      setHoveredNodeId(hoveredNode ? hoveredNode.id : null)
      setHoveredEdgeId(hoveredNode ? null : getEdgeAtPoint(e.clientX, e.clientY))
    }

    const deltaX = e.clientX - canvasState.mousePos.x
    const deltaY = e.clientY - canvasState.mousePos.y

    if (canvasState.isConnecting && canvasState.connectionStart) {
      // Update connection line
      const targetPort = getPortAtPoint(e.clientX, e.clientY)
      const canSnap = targetPort &&
        targetPort.port.type === 'input' &&
        targetPort.nodeId !== canvasState.connectionStart.nodeId
      setConnectionTarget(canSnap ? { nodeId: targetPort.nodeId, portId: targetPort.portId } : null)

      setCanvasState(prev => ({
        ...prev,
        mousePos: { x: e.clientX, y: e.clientY }
      }))
    } else if (canvasState.isDragging && canvasState.selectedNode) {
      // Move selected node
      const canvasDelta = {
        x: deltaX / canvasState.viewport.zoom,
        y: deltaY / canvasState.viewport.zoom
      }

      setCanvasState(prev => ({
        ...prev,
        nodes: prev.nodes.map(node => 
          node.id === prev.selectedNode
            ? { ...node, x: node.x + canvasDelta.x, y: node.y + canvasDelta.y }
            : node
        ),
        mousePos: { x: e.clientX, y: e.clientY }
      }))

      // Update parent state
      const updatedNodes = canvasState.nodes.map(node => 
        node.id === canvasState.selectedNode
          ? { ...node, x: node.x + canvasDelta.x, y: node.y + canvasDelta.y }
          : node
      )
      onNodesChange(updatedNodes)
    } else if (canvasState.isDragging) {
      // Move viewport
      setCanvasState(prev => ({
        ...prev,
        viewport: {
          ...prev.viewport,
          x: prev.viewport.x + deltaX,
          y: prev.viewport.y + deltaY
        },
        mousePos: { x: e.clientX, y: e.clientY }
      }))
    }
  }, [canvasState, onNodesChange, getNodeAtPoint, getEdgeAtPoint, getPortAtPoint])

  const handleMouseUp = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    if (canvasState.isConnecting && canvasState.connectionStart) {
      // Check if we're over a target port
      const targetPort = getPortAtPoint(e.clientX, e.clientY)
      
      if (targetPort &&
          targetPort.nodeId !== canvasState.connectionStart.nodeId &&
          targetPort.port.type === 'input') {
        // Create edge
        const newEdge: CanvasEdge = {
          id: `edge_${Date.now()}`,
          sourceNode: canvasState.connectionStart.nodeId,
          sourcePort: canvasState.connectionStart.portId,
          targetNode: targetPort.nodeId,
          targetPort: targetPort.portId
        }

        const updatedEdges = [...edges, newEdge]
        onEdgesChange(updatedEdges)
      }
    }

    // Reset dragging state
    setCanvasState(prev => ({
      ...prev,
      isDragging: false,
      isConnecting: false,
      connectionStart: null
    }))
    setConnectionTarget(null)
  }, [canvasState, getPortAtPoint, edges, onEdgesChange])

  const handleContextMenu = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    e.preventDefault()
    const targetNode = getNodeAtPoint(e.clientX, e.clientY)
    if (!targetNode) {
      setContextMenu(null)
      return
    }

    const containerPos = screenToContainer(e.clientX, e.clientY)
    setContextMenu({ nodeId: targetNode.id, x: containerPos.x, y: containerPos.y })
  }, [getNodeAtPoint, screenToContainer])

  const updateNodeData = useCallback((nodeId: string, updates: Record<string, any>) => {
    const updatedNodes = canvasState.nodes.map((node) =>
      node.id === nodeId ? { ...node, data: { ...node.data, ...updates } } : node
    )
    setCanvasState((prev) => ({ ...prev, nodes: updatedNodes }))
    onNodesChange(updatedNodes)
  }, [canvasState.nodes, onNodesChange])

  const handleExecuteNode = useCallback((nodeId: string) => {
    updateNodeData(nodeId, {
      lastExecutedAt: new Date().toISOString(),
      lastExecutionStatus: 'queued'
    })
  }, [updateNodeData])

  const handleToggleNodeActive = useCallback((nodeId: string) => {
    const node = canvasState.nodes.find((item) => item.id === nodeId)
    const isActive = node?.data?.isActive ?? true
    updateNodeData(nodeId, { isActive: !isActive })
  }, [canvasState.nodes, updateNodeData])

  const handleDeleteNode = useCallback((nodeId: string) => {
    const updatedNodes = canvasState.nodes.filter((node) => node.id !== nodeId)
    const updatedEdges = canvasState.edges.filter(
      (edge) => edge.sourceNode !== nodeId && edge.targetNode !== nodeId
    )
    setCanvasState((prev) => ({ ...prev, nodes: updatedNodes, edges: updatedEdges }))
    onNodesChange(updatedNodes)
    onEdgesChange(updatedEdges)
    setContextMenu(null)
  }, [canvasState.nodes, canvasState.edges, onNodesChange, onEdgesChange])

  const handleInsertNodeOnEdge = useCallback((edgeId: string) => {
    const edge = canvasState.edges.find((item) => item.id === edgeId)
    if (!edge) return

    const sourceNode = canvasState.nodes.find((node) => node.id === edge.sourceNode)
    const targetNode = canvasState.nodes.find((node) => node.id === edge.targetNode)
    if (!sourceNode || !targetNode) return

    const midpointX = (sourceNode.x + sourceNode.width + targetNode.x) / 2
    const midpointY = (sourceNode.y + targetNode.y + targetNode.height / 2) / 2

    const newNode: CanvasNode = {
      id: `agent_action-${Date.now()}`,
      type: 'agent_action',
      x: midpointX - 90,
      y: midpointY - 40,
      width: 180,
      height: 80,
      data: { label: 'AI Agent' },
      inputs: [],
      outputs: []
    }

    const newEdgeA: CanvasEdge = {
      id: `edge_${Date.now()}_a`,
      sourceNode: edge.sourceNode,
      sourcePort: edge.sourcePort,
      targetNode: newNode.id,
      targetPort: 'input'
    }

    const newEdgeB: CanvasEdge = {
      id: `edge_${Date.now()}_b`,
      sourceNode: newNode.id,
      sourcePort: 'output',
      targetNode: edge.targetNode,
      targetPort: edge.targetPort
    }

    const updatedNodes = [...canvasState.nodes, newNode]
    const updatedEdges = canvasState.edges.filter((item) => item.id !== edgeId)
      .concat([newEdgeA, newEdgeB])

    setCanvasState((prev) => ({ ...prev, nodes: updatedNodes, edges: updatedEdges }))
    onNodesChange(updatedNodes)
    onEdgesChange(updatedEdges)
    setHoveredEdgeId(null)
  }, [canvasState.edges, canvasState.nodes, onEdgesChange, onNodesChange])

  const handleRenameNode = useCallback((nodeId: string) => {
    const node = canvasState.nodes.find((item) => item.id === nodeId)
    const nextName = window.prompt('Rename node', node?.data?.label || '')
    if (nextName) {
      updateNodeData(nodeId, { label: nextName })
    }
    setContextMenu(null)
  }, [canvasState.nodes, updateNodeData])

  const handlePinNode = useCallback((nodeId: string) => {
    const node = canvasState.nodes.find((item) => item.id === nodeId)
    const isPinned = node?.data?.pinned ?? false
    updateNodeData(nodeId, { pinned: !isPinned })
    setContextMenu(null)
  }, [canvasState.nodes, updateNodeData])

  const handleCopyNode = useCallback((nodeId: string) => {
    const node = canvasState.nodes.find((item) => item.id === nodeId)
    if (node) {
      setClipboardNode(node)
    }
    setContextMenu(null)
  }, [canvasState.nodes])

  const handleDuplicateNode = useCallback((nodeId: string) => {
    const node = canvasState.nodes.find((item) => item.id === nodeId)
    if (!node) return

    const duplicate: CanvasNode = {
      ...node,
      id: `${node.type}-${Date.now()}`,
      x: node.x + 40,
      y: node.y + 40,
      data: { ...node.data, label: `${node.data?.label || node.type} Copy` }
    }
    const updatedNodes = [...canvasState.nodes, duplicate]
    setCanvasState((prev) => ({ ...prev, nodes: updatedNodes }))
    onNodesChange(updatedNodes)
    setContextMenu(null)
  }, [canvasState.nodes, onNodesChange])

  // Handle zoom
  const handleZoom = useCallback((delta: number) => {
    setCanvasState(prev => {
      const newZoom = Math.max(0.1, Math.min(3, prev.viewport.zoom + delta))
      return {
        ...prev,
        viewport: { ...prev.viewport, zoom: newZoom }
      }
    })
  }, [])

  // Handle double-click for adding nodes

  // Main rendering function
  const render = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const { width, height } = canvas
    const { viewport } = canvasState

    // Clear canvas
    ctx.clearRect(0, 0, width, height)

    // Save context state
    ctx.save()

    // Apply viewport transformation
    ctx.translate(viewport.x, viewport.y)
    ctx.scale(viewport.zoom, viewport.zoom)

    // Draw grid
    ctx.strokeStyle = '#e5e7eb'
    ctx.lineWidth = 1 / viewport.zoom
    const gridSize = 20
    for (let x = -viewport.x / viewport.zoom; x < (width - viewport.x) / viewport.zoom; x += gridSize) {
      ctx.beginPath()
      ctx.moveTo(x, -viewport.y / viewport.zoom)
      ctx.lineTo(x, (height - viewport.y) / viewport.zoom)
      ctx.stroke()
    }
    for (let y = -viewport.y / viewport.zoom; y < (height - viewport.y) / viewport.zoom; y += gridSize) {
      ctx.beginPath()
      ctx.moveTo(-viewport.x / viewport.zoom, y)
      ctx.lineTo((width - viewport.x) / viewport.zoom, y)
      ctx.stroke()
    }

    const drawBezierEdge = (x1: number, y1: number, x2: number, y2: number) => {
      const offset = Math.max(60, Math.abs(x2 - x1) * 0.35)
      ctx.beginPath()
      ctx.moveTo(x1, y1)
      ctx.bezierCurveTo(x1 + offset, y1, x2 - offset, y2, x2, y2)
    }

    // Draw edges
    ctx.lineWidth = 2.5 / viewport.zoom
    for (const edge of canvasState.edges) {
      const sourceNode = canvasState.nodes.find(n => n.id === edge.sourceNode)
      const targetNode = canvasState.nodes.find(n => n.id === edge.targetNode)
      
      if (sourceNode && targetNode) {
        const x1 = sourceNode.x + sourceNode.width
        const y1 = sourceNode.y + sourceNode.height / 2
        const x2 = targetNode.x
        const y2 = targetNode.y + targetNode.height / 2

        const isHovered = edge.id === hoveredEdgeId
        const isSelected = edge.id === canvasState.selectedEdge

        if (isHovered || isSelected) {
          ctx.strokeStyle = isSelected ? '#0ea5e9' : '#38bdf8'
          ctx.lineWidth = (isSelected ? 4 : 3) / viewport.zoom
          drawBezierEdge(x1, y1, x2, y2)
          ctx.stroke()
        }

        ctx.strokeStyle = '#1f2937'
        ctx.lineWidth = 2.5 / viewport.zoom
        drawBezierEdge(x1, y1, x2, y2)
        ctx.stroke()
      }
    }

    // Draw connection line being created
    if (canvasState.isConnecting && canvasState.connectionStart) {
      const sourceNode = canvasState.nodes.find(n => n.id === canvasState.connectionStart!.nodeId)
      if (sourceNode) {
        const mouseCanvas = screenToCanvas(canvasState.mousePos.x, canvasState.mousePos.y)
        
        ctx.strokeStyle = '#3b82f6'
        ctx.lineWidth = 2 / viewport.zoom
        ctx.setLineDash([5 / viewport.zoom, 5 / viewport.zoom])
        drawBezierEdge(
          sourceNode.x + sourceNode.width,
          sourceNode.y + sourceNode.height / 2,
          mouseCanvas.x,
          mouseCanvas.y
        )
        ctx.stroke()
        ctx.setLineDash([])
      }
    }

    if (connectionTarget) {
      const targetNode = canvasState.nodes.find((node) => node.id === connectionTarget.nodeId)
      if (targetNode) {
        const hintX = targetNode.x
        const hintY = targetNode.y + targetNode.height / 2
        ctx.fillStyle = '#22c55e'
        ctx.beginPath()
        ctx.arc(hintX, hintY, 6 / viewport.zoom, 0, Math.PI * 2)
        ctx.fill()
      }
    }

    // Draw nodes
    for (const node of canvasState.nodes) {
      const isActive = node.data?.isActive !== false
      const baseColor = nodeConfig.colors[node.type as keyof typeof nodeConfig.colors] || nodeConfig.colors.utility

      // Node background
      ctx.fillStyle = node.id === canvasState.selectedNode ? nodeConfig.colors.selected : baseColor
      if (!isActive) {
        ctx.fillStyle = '#9ca3af'
      }
      
      // Draw rounded rectangle
      ctx.beginPath()
      ctx.roundRect(node.x, node.y, node.width, node.height, nodeConfig.cornerRadius)
      ctx.fill()

      // Node header
      ctx.fillStyle = isActive ? 'rgba(0, 0, 0, 0.1)' : 'rgba(0, 0, 0, 0.18)'
      ctx.beginPath()
      ctx.roundRect(node.x, node.y, node.width, nodeConfig.headerHeight, [nodeConfig.cornerRadius, nodeConfig.cornerRadius, 0, 0])
      ctx.fill()

      // Node text
      ctx.fillStyle = '#ffffff'
      ctx.font = `${14 / viewport.zoom}px sans-serif`
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillText(node.data.label || node.type, node.x + node.width / 2, node.y + nodeConfig.headerHeight / 2)

      const nodeNotes = node.data?.settings?.notes
      if (node.data?.settings?.displayNote && nodeNotes) {
        const noteText = String(nodeNotes).slice(0, 40)
        ctx.font = `${10 / viewport.zoom}px sans-serif`
        ctx.fillStyle = 'rgba(255, 255, 255, 0.9)'
        ctx.fillText(
          noteText,
          node.x + node.width / 2,
          node.y + nodeConfig.headerHeight + 18
        )
      }

      // Draw ports
      ctx.fillStyle = '#ffffff'
      // Input ports
      for (const port of node.inputs) {
        ctx.beginPath()
        ctx.arc(node.x, node.y + node.height / 2, nodeConfig.portSize / viewport.zoom, 0, Math.PI * 2)
        ctx.fill()
      }
      // Output ports
      for (const port of node.outputs) {
        ctx.beginPath()
        ctx.arc(node.x + node.width, node.y + node.height / 2, nodeConfig.portSize / viewport.zoom, 0, Math.PI * 2)
        ctx.fill()
      }
    }

    // Restore context state
    ctx.restore()
  }, [canvasState, screenToCanvas, nodeConfig, hoveredEdgeId, connectionTarget])

  // Setup canvas and render loop
  useEffect(() => {
    const canvas = canvasRef.current
    const container = containerRef.current
    
    if (canvas && container) {
      // Set canvas size
      canvas.width = container.clientWidth
      canvas.height = container.clientHeight

      // Initial render
      render()

      // Handle resize
      const handleResize = () => {
        canvas.width = container.clientWidth
        canvas.height = container.clientHeight
        render()
      }

      window.addEventListener('resize', handleResize)
      return () => window.removeEventListener('resize', handleResize)
    }
  }, [render])

  // Re-render when state changes
  useEffect(() => {
    render()
  }, [render])

  useEffect(() => {
    if (!contextMenu) return

    const handleClick = (event: MouseEvent) => {
      setContextMenu(null)
    }

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setContextMenu(null)
      }
    }

    window.addEventListener('click', handleClick)
    window.addEventListener('keydown', handleKeyDown)

    return () => {
      window.removeEventListener('click', handleClick)
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [contextMenu])

  const hoveredNode = hoveredNodeId
    ? canvasState.nodes.find((node) => node.id === hoveredNodeId) || null
    : null

  const hoveredEdge = hoveredEdgeId
    ? canvasState.edges.find((edge) => edge.id === hoveredEdgeId) || null
    : null

  const hoveredEdgePosition = hoveredEdge
    ? (() => {
        const sourceNode = canvasState.nodes.find((node) => node.id === hoveredEdge.sourceNode)
        const targetNode = canvasState.nodes.find((node) => node.id === hoveredEdge.targetNode)
        if (!sourceNode || !targetNode) return null
        const midpointX = (sourceNode.x + sourceNode.width + targetNode.x) / 2
        const midpointY = (sourceNode.y + targetNode.y + targetNode.height / 2) / 2
        const { zoom, x: viewX, y: viewY } = canvasState.viewport
        return {
          x: midpointX * zoom + viewX - 14,
          y: midpointY * zoom + viewY - 14
        }
      })()
    : null

  return (
    <div
      ref={containerRef}
      className={`relative w-full h-full bg-gray-50 ${className}`}
      onMouseLeave={() => setHoveredNodeId(null)}
    >
      <canvas
        ref={canvasRef}
        className="absolute inset-0 cursor-crosshair"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onContextMenu={handleContextMenu}
      />


      {hoveredNode && (
        <div
          className="absolute z-20 flex items-center gap-1"
          style={getNodeOverlayPosition(hoveredNode)}
          onMouseDown={(event) => event.stopPropagation()}
          onClick={(event) => event.stopPropagation()}
          onMouseEnter={() => setHoveredNodeId(hoveredNode.id)}
        >
          <Button
            size="icon"
            variant="secondary"
            className="h-7 w-7"
            onClick={() => handleExecuteNode(hoveredNode.id)}
            title="Execute"
          >
            <Play className="h-3 w-3" />
          </Button>
          <Button
            size="icon"
            variant="secondary"
            className="h-7 w-7"
            onClick={() => handleToggleNodeActive(hoveredNode.id)}
            title="Deactivate"
          >
            <Power className="h-3 w-3" />
          </Button>
          <Button
            size="icon"
            variant="secondary"
            className="h-7 w-7"
            onClick={() => handleDeleteNode(hoveredNode.id)}
            title="Delete"
          >
            <Trash2 className="h-3 w-3" />
          </Button>
        </div>
      )}

      {contextMenu && (
        <div
          className="absolute z-30 min-w-[180px] rounded-md border bg-background shadow-lg"
          style={{ left: contextMenu.x, top: contextMenu.y }}
          onMouseDown={(event) => event.stopPropagation()}
        >
          <div className="flex flex-col p-1 text-xs">
            <Button
              variant="ghost"
              size="sm"
              className="justify-start"
              onClick={() => {
                onNodeSelect(contextMenu.nodeId)
                setContextMenu(null)
              }}
            >
              <MoreHorizontal className="mr-2 h-3 w-3" />
              Open node
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="justify-start"
              onClick={() => handleExecuteNode(contextMenu.nodeId)}
            >
              <Play className="mr-2 h-3 w-3" />
              Execute step
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="justify-start"
              onClick={() => handleRenameNode(contextMenu.nodeId)}
            >
              <Edit2 className="mr-2 h-3 w-3" />
              Rename node
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="justify-start"
              onClick={() => handleToggleNodeActive(contextMenu.nodeId)}
            >
              <Power className="mr-2 h-3 w-3" />
              {canvasState.nodes.find((node) => node.id === contextMenu.nodeId)?.data?.isActive === false
                ? 'Activate node'
                : 'Deactivate node'}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="justify-start"
              onClick={() => handlePinNode(contextMenu.nodeId)}
            >
              <Pin className="mr-2 h-3 w-3" />
              {canvasState.nodes.find((node) => node.id === contextMenu.nodeId)?.data?.pinned
                ? 'Unpin node'
                : 'Pin node'}
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="justify-start"
              onClick={() => handleCopyNode(contextMenu.nodeId)}
            >
              <Copy className="mr-2 h-3 w-3" />
              Copy node
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="justify-start"
              onClick={() => handleDuplicateNode(contextMenu.nodeId)}
            >
              <Copy className="mr-2 h-3 w-3" />
              Duplicate node
            </Button>
            <Button
              variant="ghost"
              size="sm"
              className="justify-start text-destructive"
              onClick={() => handleDeleteNode(contextMenu.nodeId)}
            >
              <Trash2 className="mr-2 h-3 w-3" />
              Delete node
            </Button>
          </div>
        </div>
      )}

      {hoveredEdge && hoveredEdgePosition && (
        <div
          className="absolute z-20"
          style={{ left: hoveredEdgePosition.x, top: hoveredEdgePosition.y }}
          onMouseDown={(event) => event.stopPropagation()}
          onClick={(event) => event.stopPropagation()}
          onMouseEnter={() => setHoveredEdgeId(hoveredEdge.id)}
        >
          <Button
            size="icon"
            variant="secondary"
            className="h-7 w-7"
            onClick={() => handleInsertNodeOnEdge(hoveredEdge.id)}
            title="Insert node"
          >
            <Plus className="h-3 w-3" />
          </Button>
        </div>
      )}
      
      {/* Controls */}
      <div className="absolute top-4 left-4 flex flex-col gap-2">
        <Card className="p-2">
          <div className="flex flex-col gap-1">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => handleZoom(0.1)}
            >
              <ZoomIn className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => handleZoom(-0.1)}
            >
              <ZoomOut className="h-4 w-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => setCanvasState(prev => ({ ...prev, viewport: { x: 0, y: 0, zoom: 1 } }))}
            >
              <Maximize className="h-4 w-4" />
            </Button>
          </div>
        </Card>
      </div>

      {/* Status */}
      <div className="absolute bottom-4 left-4">
        <Card className="px-3 py-2">
          <div className="text-xs text-muted-foreground">
            Zoom: {Math.round(canvasState.viewport.zoom * 100)}% | 
            Nodes: {canvasState.nodes.length} | 
            Edges: {canvasState.edges.length}
          </div>
        </Card>
      </div>
    </div>
  )
}
