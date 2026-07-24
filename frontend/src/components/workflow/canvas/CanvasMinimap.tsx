/**
 * Canvas Minimap Component
 *
 * Provides a small overview of the entire workflow canvas,
 * showing all nodes and the current viewport position.
 */

import React, { useRef, useEffect, useCallback } from 'react'
import { Card } from '@/components/ui/card'
import type { CanvasNode, CanvasEdge, CanvasViewport } from './CustomWorkflowCanvas'

interface CanvasMinimapProps {
  nodes: CanvasNode[]
  edges: CanvasEdge[]
  viewport: CanvasViewport
  canvasWidth: number
  canvasHeight: number
  onViewportChange: (viewport: CanvasViewport) => void
}

const MINIMAP_WIDTH = 200
const MINIMAP_HEIGHT = 150
const MINIMAP_PADDING = 20

export const CanvasMinimap: React.FC<CanvasMinimapProps> = ({
  nodes,
  edges,
  viewport,
  canvasWidth,
  canvasHeight,
  onViewportChange
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const isDraggingRef = useRef(false)

  // Calculate the bounding box of all nodes
  const getBoundingBox = useCallback(() => {
    if (nodes.length === 0) {
      return { minX: 0, minY: 0, maxX: 500, maxY: 400 }
    }

    const minX = Math.min(...nodes.map(n => n.x))
    const maxX = Math.max(...nodes.map(n => n.x + n.width))
    const minY = Math.min(...nodes.map(n => n.y))
    const maxY = Math.max(...nodes.map(n => n.y + n.height))

    return {
      minX: minX - MINIMAP_PADDING,
      minY: minY - MINIMAP_PADDING,
      maxX: maxX + MINIMAP_PADDING,
      maxY: maxY + MINIMAP_PADDING
    }
  }, [nodes])

  // Calculate scale factor for minimap
  const getScale = useCallback(() => {
    const bbox = getBoundingBox()
    const contentWidth = bbox.maxX - bbox.minX
    const contentHeight = bbox.maxY - bbox.minY

    const scaleX = (MINIMAP_WIDTH - 10) / contentWidth
    const scaleY = (MINIMAP_HEIGHT - 10) / contentHeight

    return Math.min(scaleX, scaleY, 0.15)
  }, [getBoundingBox])

  // Convert minimap coordinates to canvas coordinates
  const minimapToCanvas = useCallback((minimapX: number, minimapY: number) => {
    const bbox = getBoundingBox()
    const scale = getScale()

    const canvasX = (minimapX - 5) / scale + bbox.minX
    const canvasY = (minimapY - 5) / scale + bbox.minY

    return { x: canvasX, y: canvasY }
  }, [getBoundingBox, getScale])

  // Handle click/drag on minimap to navigate
  const handleMinimapClick = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current
    if (!canvas) return

    const rect = canvas.getBoundingClientRect()
    const minimapX = e.clientX - rect.left
    const minimapY = e.clientY - rect.top

    const canvasPos = minimapToCanvas(minimapX, minimapY)

    // Center viewport on clicked position
    const newViewportX = canvasWidth / 2 - canvasPos.x * viewport.zoom
    const newViewportY = canvasHeight / 2 - canvasPos.y * viewport.zoom

    onViewportChange({
      ...viewport,
      x: newViewportX,
      y: newViewportY
    })
  }, [minimapToCanvas, viewport, canvasWidth, canvasHeight, onViewportChange])

  const handleMouseDown = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    isDraggingRef.current = true
    handleMinimapClick(e)
  }, [handleMinimapClick])

  const handleMouseMove = useCallback((e: React.MouseEvent<HTMLCanvasElement>) => {
    if (!isDraggingRef.current) return
    handleMinimapClick(e)
  }, [handleMinimapClick])

  const handleMouseUp = useCallback(() => {
    isDraggingRef.current = false
  }, [])

  const handleMouseLeave = useCallback(() => {
    isDraggingRef.current = false
  }, [])

  // Render minimap
  const render = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    // Clear canvas
    ctx.clearRect(0, 0, MINIMAP_WIDTH, MINIMAP_HEIGHT)

    // Background
    ctx.fillStyle = '#f8fafc'
    ctx.fillRect(0, 0, MINIMAP_WIDTH, MINIMAP_HEIGHT)

    const bbox = getBoundingBox()
    const scale = getScale()

    ctx.save()
    ctx.translate(5, 5)
    ctx.scale(scale, scale)
    ctx.translate(-bbox.minX, -bbox.minY)

    // Draw edges
    ctx.strokeStyle = '#94a3b8'
    ctx.lineWidth = 2 / scale
    for (const edge of edges) {
      const sourceNode = nodes.find(n => n.id === edge.sourceNode)
      const targetNode = nodes.find(n => n.id === edge.targetNode)

      if (sourceNode && targetNode) {
        const x1 = sourceNode.x + sourceNode.width
        const y1 = sourceNode.y + sourceNode.height / 2
        const x2 = targetNode.x
        const y2 = targetNode.y + targetNode.height / 2

        ctx.beginPath()
        ctx.moveTo(x1, y1)
        ctx.lineTo(x2, y2)
        ctx.stroke()
      }
    }

    // Draw nodes
    const nodeColors: Record<string, string> = {
      trigger: '#10b981',
      start_trigger: '#10b981',
      webhook_trigger: '#10b981',
      action: '#3b82f6',
      agent_action: '#3b82f6',
      script_execution: '#3b82f6',
      control: '#8b5cf6',
      transform: '#84cc16',
      content_generator: '#84cc16',
      integration: '#f59e0b',
      social_publisher: '#f59e0b',
      ai: '#ec4899',
      media_analyzer: '#ec4899',
      utility: '#6b7280'
    }

    for (const node of nodes) {
      ctx.fillStyle = nodeColors[node.type] || '#6b7280'
      ctx.fillRect(node.x, node.y, node.width, node.height)
    }

    // Draw viewport rectangle
    const viewportLeft = -viewport.x / viewport.zoom
    const viewportTop = -viewport.y / viewport.zoom
    const viewportWidth = canvasWidth / viewport.zoom
    const viewportHeight = canvasHeight / viewport.zoom

    ctx.strokeStyle = '#0ea5e9'
    ctx.lineWidth = 3 / scale
    ctx.fillStyle = 'rgba(14, 165, 233, 0.1)'
    ctx.beginPath()
    ctx.rect(viewportLeft, viewportTop, viewportWidth, viewportHeight)
    ctx.fill()
    ctx.stroke()

    ctx.restore()

    // Border
    ctx.strokeStyle = '#e2e8f0'
    ctx.lineWidth = 1
    ctx.strokeRect(0, 0, MINIMAP_WIDTH, MINIMAP_HEIGHT)
  }, [nodes, edges, viewport, canvasWidth, canvasHeight, getBoundingBox, getScale])

  useEffect(() => {
    render()
  }, [render])

  return (
    <Card className="absolute bottom-4 right-4 p-1 bg-white/90 backdrop-blur-sm shadow-lg">
      <canvas
        ref={canvasRef}
        width={MINIMAP_WIDTH}
        height={MINIMAP_HEIGHT}
        className="cursor-pointer rounded"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseLeave}
      />
    </Card>
  )
}
