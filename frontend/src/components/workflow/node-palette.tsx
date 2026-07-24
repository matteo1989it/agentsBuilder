/**
 * Node Palette Component
 *
 * Displays available node types that can be added to the workflow.
 * Users can click on nodes to add them to the canvas.
 */

import { Shield, Server, GitBranch, FileSearch, Tag, Shuffle, Repeat, Bot, Database, Circle, StickyNote, UserCheck } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'

interface NodePaletteProps {
  onAddNode: (nodeType: string) => void
}

interface NodeTypeInfo {
  type: string
  label: string
  description: string
  icon: React.ReactNode
  color: string
  priority: number
}

const nodeTypes: NodeTypeInfo[] = [
  {
    type: 'guardrails',
    label: 'Guardrails',
    description: 'Safety checks and validation',
    icon: <Shield className="h-4 w-4" />,
    color: 'text-red-500',
    priority: 1,
  },
  {
    type: 'mcp',
    label: 'MCP Tool',
    description: 'Call external MCP tools',
    icon: <Server className="h-4 w-4" />,
    color: 'text-purple-500',
    priority: 2,
  },
  {
    type: 'ifelse',
    label: 'If/Else',
    description: 'Conditional branching',
    icon: <GitBranch className="h-4 w-4" />,
    color: 'text-orange-500',
    priority: 3,
  },
  {
    type: 'filesearch',
    label: 'File Search',
    description: 'Search documents with RAG',
    icon: <FileSearch className="h-4 w-4" />,
    color: 'text-blue-500',
    priority: 4,
  },
  {
    type: 'classify',
    label: 'Classify',
    description: 'Categorize inputs',
    icon: <Tag className="h-4 w-4" />,
    color: 'text-yellow-500',
    priority: 5,
  },
  {
    type: 'transform',
    label: 'Transform',
    description: 'Modify data',
    icon: <Shuffle className="h-4 w-4" />,
    color: 'text-teal-500',
    priority: 6,
  },
  {
    type: 'while',
    label: 'While Loop',
    description: 'Repeat until condition met',
    icon: <Repeat className="h-4 w-4" />,
    color: 'text-indigo-500',
    priority: 7,
  },
  {
    type: 'agent',
    label: 'Agent',
    description: 'Execute AI agent',
    icon: <Bot className="h-4 w-4" />,
    color: 'text-blue-600',
    priority: 8,
  },
  {
    type: 'setstate',
    label: 'Set State',
    description: 'Store variables',
    icon: <Database className="h-4 w-4" />,
    color: 'text-pink-500',
    priority: 9,
  },
  {
    type: 'end',
    label: 'End',
    description: 'Workflow completion',
    icon: <Circle className="h-4 w-4" />,
    color: 'text-gray-500',
    priority: 10,
  },
  {
    type: 'note',
    label: 'Note',
    description: 'Add documentation',
    icon: <StickyNote className="h-4 w-4" />,
    color: 'text-gray-400',
    priority: 11,
  },
  {
    type: 'userapproval',
    label: 'User Approval',
    description: 'Manual review step',
    icon: <UserCheck className="h-4 w-4" />,
    color: 'text-green-600',
    priority: 12,
  },
]

export function NodePalette({ onAddNode }: NodePaletteProps) {
  return (
    <div className="space-y-4">
      <div>
        <h3 className="text-sm font-semibold mb-2">Node Palette</h3>
        <p className="text-xs text-muted-foreground mb-4">
          Click to add nodes to your workflow
        </p>
      </div>

      <div className="space-y-2">
        {nodeTypes.map((node) => (
          <Button
            key={node.type}
            variant="outline"
            className="w-full justify-start text-left h-auto py-3"
            onClick={() => onAddNode(node.type)}
          >
            <div className="flex items-start gap-3 w-full">
              <div className={node.color}>{node.icon}</div>
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium">{node.label}</div>
                <div className="text-xs text-muted-foreground">
                  {node.description}
                </div>
              </div>
            </div>
          </Button>
        ))}
      </div>

      <Card className="p-4 mt-6">
        <h4 className="text-sm font-semibold mb-2">Tips</h4>
        <ul className="text-xs text-muted-foreground space-y-2">
          <li>• Drag nodes to reposition them</li>
          <li>• Connect nodes by dragging handles</li>
          <li>• Click nodes to configure them</li>
          <li>• Use Ctrl+C/V to copy/paste</li>
          <li>• Press Delete to remove nodes</li>
        </ul>
      </Card>
    </div>
  )
}
