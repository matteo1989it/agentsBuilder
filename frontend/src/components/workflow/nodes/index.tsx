/**
 * Custom node types for React Flow workflow builder.
 *
 * Each node represents a different workflow step type.
 */

import { memo } from 'react'
import { Handle, Position, NodeProps } from 'reactflow'
import { Shield, Server, GitBranch, FileSearch, Tag, Shuffle, Repeat, Bot, Database, Circle, StickyNote, UserCheck } from 'lucide-react'

// Base node styling
const baseNodeClass = 'px-4 py-3 shadow-md rounded-lg border-2 bg-white min-w-[150px]'

// Start Node
export const StartNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-green-500`}>
      <Handle type="source" position={Position.Right} />
      <div className="flex items-center gap-2">
        <Circle className="h-5 w-5 text-green-500 fill-green-500" />
        <div>
          <div className="text-sm font-bold">Start</div>
          <div className="text-xs text-gray-500">Workflow entry point</div>
        </div>
      </div>
    </div>
  )
})
StartNode.displayName = 'StartNode'

// Guardrails Node (Priority 1)
export const GuardrailsNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-red-500`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      <div className="flex items-center gap-2">
        <Shield className="h-5 w-5 text-red-500" />
        <div>
          <div className="text-sm font-bold">Guardrails</div>
          <div className="text-xs text-gray-500">Safety & validation</div>
        </div>
      </div>
    </div>
  )
})
GuardrailsNode.displayName = 'GuardrailsNode'

// MCP Node (Priority 2)
export const MCPNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-purple-500`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      <div className="flex items-center gap-2">
        <Server className="h-5 w-5 text-purple-500" />
        <div>
          <div className="text-sm font-bold">MCP Tool</div>
          <div className="text-xs text-gray-500">External tool call</div>
        </div>
      </div>
    </div>
  )
})
MCPNode.displayName = 'MCPNode'

// If/Else Node (Priority 3)
export const IfElseNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-orange-500`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} id="true" style={{ top: '30%' }} />
      <Handle type="source" position={Position.Right} id="false" style={{ top: '70%' }} />
      <div className="flex items-center gap-2">
        <GitBranch className="h-5 w-5 text-orange-500" />
        <div>
          <div className="text-sm font-bold">If/Else</div>
          <div className="text-xs text-gray-500">Conditional branch</div>
        </div>
      </div>
      <div className="mt-2 text-xs text-gray-500">
        <div>✓ True →</div>
        <div>✗ False →</div>
      </div>
    </div>
  )
})
IfElseNode.displayName = 'IfElseNode'

// File Search Node (Priority 4)
export const FileSearchNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-blue-500`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      <div className="flex items-center gap-2">
        <FileSearch className="h-5 w-5 text-blue-500" />
        <div>
          <div className="text-sm font-bold">File Search</div>
          <div className="text-xs text-gray-500">RAG document search</div>
        </div>
      </div>
    </div>
  )
})
FileSearchNode.displayName = 'FileSearchNode'

// Classify Node (Priority 5)
export const ClassifyNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-yellow-500`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      <div className="flex items-center gap-2">
        <Tag className="h-5 w-5 text-yellow-500" />
        <div>
          <div className="text-sm font-bold">Classify</div>
          <div className="text-xs text-gray-500">Categorize input</div>
        </div>
      </div>
    </div>
  )
})
ClassifyNode.displayName = 'ClassifyNode'

// Transform Node (Priority 6)
export const TransformNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-teal-500`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      <div className="flex items-center gap-2">
        <Shuffle className="h-5 w-5 text-teal-500" />
        <div>
          <div className="text-sm font-bold">Transform</div>
          <div className="text-xs text-gray-500">Modify data</div>
        </div>
      </div>
    </div>
  )
})
TransformNode.displayName = 'TransformNode'

// While Node (Priority 7)
export const WhileNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-indigo-500`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} id="continue" style={{ top: '30%' }} />
      <Handle type="source" position={Position.Right} id="exit" style={{ top: '70%' }} />
      <div className="flex items-center gap-2">
        <Repeat className="h-5 w-5 text-indigo-500" />
        <div>
          <div className="text-sm font-bold">While Loop</div>
          <div className="text-xs text-gray-500">Repeat until condition</div>
        </div>
      </div>
      <div className="mt-2 text-xs text-gray-500">
        <div>↻ Continue →</div>
        <div>✓ Exit →</div>
      </div>
    </div>
  )
})
WhileNode.displayName = 'WhileNode'

// Agent Node (Priority 8)
export const AgentNode = memo(({ data }: NodeProps) => {
  const agentName = data?.agentName || 'Select Agent'
  const agentType = data?.agentType || 'simple'
  const workflowPattern = data?.workflowPattern
  const isWorkflow = agentType === 'workflow'

  // Pattern display names
  const patternLabels: Record<string, string> = {
    chain: 'Chain',
    parallel: 'Parallel',
    router: 'Router',
    orchestrator: 'Orchestrator',
    evaluator_optimizer: 'Eval-Opt',
    agents_as_tools: 'Tools',
  }

  return (
    <div className={`${baseNodeClass} ${isWorkflow ? 'border-purple-600' : 'border-blue-600'} min-w-[180px]`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      <div className="flex items-center gap-2">
        <Bot className={`h-5 w-5 ${isWorkflow ? 'text-purple-600' : 'text-blue-600'}`} />
        <div className="flex-1 min-w-0">
          <div className="text-sm font-bold truncate">{agentName}</div>
          <div className="flex items-center gap-1 mt-0.5">
            <span className={`text-[10px] px-1.5 py-0.5 rounded ${
              isWorkflow
                ? 'bg-purple-100 text-purple-700'
                : 'bg-blue-100 text-blue-700'
            }`}>
              {isWorkflow ? 'Workflow' : 'Simple'}
            </span>
            {isWorkflow && workflowPattern && (
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 text-gray-600">
                {patternLabels[workflowPattern] || workflowPattern}
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  )
})
AgentNode.displayName = 'AgentNode'

// Set State Node (Priority 9)
export const SetStateNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-pink-500`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} />
      <div className="flex items-center gap-2">
        <Database className="h-5 w-5 text-pink-500" />
        <div>
          <div className="text-sm font-bold">Set State</div>
          <div className="text-xs text-gray-500">Store variables</div>
        </div>
      </div>
    </div>
  )
})
SetStateNode.displayName = 'SetStateNode'

// End Node (Priority 10)
export const EndNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-gray-500`}>
      <Handle type="target" position={Position.Left} />
      <div className="flex items-center gap-2">
        <Circle className="h-5 w-5 text-gray-500" />
        <div>
          <div className="text-sm font-bold">End</div>
          <div className="text-xs text-gray-500">Workflow completion</div>
        </div>
      </div>
    </div>
  )
})
EndNode.displayName = 'EndNode'

// Note Node (Priority 11)
export const NoteNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-gray-300 border-dashed`}>
      <div className="flex items-center gap-2">
        <StickyNote className="h-5 w-5 text-gray-400" />
        <div>
          <div className="text-sm font-bold">Note</div>
          <div className="text-xs text-gray-500">Documentation</div>
        </div>
      </div>
    </div>
  )
})
NoteNode.displayName = 'NoteNode'

// User Approval Node (Priority 12)
export const UserApprovalNode = memo(({ data }: NodeProps) => {
  return (
    <div className={`${baseNodeClass} border-green-600`}>
      <Handle type="target" position={Position.Left} />
      <Handle type="source" position={Position.Right} id="approved" style={{ top: '30%' }} />
      <Handle type="source" position={Position.Right} id="rejected" style={{ top: '70%' }} />
      <div className="flex items-center gap-2">
        <UserCheck className="h-5 w-5 text-green-600" />
        <div>
          <div className="text-sm font-bold">User Approval</div>
          <div className="text-xs text-gray-500">Manual review</div>
        </div>
      </div>
      <div className="mt-2 text-xs text-gray-500">
        <div>✓ Approved →</div>
        <div>✗ Rejected →</div>
      </div>
    </div>
  )
})
UserApprovalNode.displayName = 'UserApprovalNode'

// Export node types for React Flow
export const nodeTypes = {
  start: StartNode,
  guardrails: GuardrailsNode,
  mcp: MCPNode,
  ifelse: IfElseNode,
  filesearch: FileSearchNode,
  classify: ClassifyNode,
  transform: TransformNode,
  while: WhileNode,
  agent: AgentNode,
  setstate: SetStateNode,
  end: EndNode,
  note: NoteNode,
  userapproval: UserApprovalNode,
}
