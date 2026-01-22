// User types
export interface User {
  _id: string
  logto_user_id: string
  email: string
  name: string
  picture?: string
  org_id: string
  role: 'admin' | 'user'
  agent_access: string[]
  profile_mappings?: Record<string, string>
  created_at: string
  last_login?: string
}

// Model configuration types
export interface ModelConfig {
  provider: 'openai' | 'anthropic' | 'ollama'
  model: string
  temperature: number
  max_tokens?: number
}

// Tool configuration types
export interface ToolConfig {
  type: 'mcp_server' | 'function' | 'api'
  name: string
  config: Record<string, any>
}

export interface MemoryConfig {
  strategy: 'window' | 'summary'
  window_size: number
  include_system: boolean
}

export interface ToolUseConfig {
  enabled: boolean
  allowlist: string[]
}

// Workflow step types
export interface WorkflowStep {
  agent_id: string
  condition?: string
  tools: string[]
  output_variables: Record<string, string>
}

// Agent types
export interface Agent {
  _id: string
  org_id: string
  name: string
  description?: string
  type: 'single' | 'workflow'
  system_prompt_template: string
  model_config: ModelConfig
  tools: ToolConfig[]
  tool_use_config?: ToolUseConfig
  memory_config?: MemoryConfig
  workflow?: WorkflowStep[]
  rag_enabled: boolean
  document_ids: string[]
  agent_variables?: Record<string, any>
  required_user_variables: string[]
  optional_user_variables: string[]
  tags?: string[]
  created_at: string
  created_by: string
  updated_at: string
}

// Conversation types
export interface Message {
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
}

export interface Conversation {
  _id: string
  user_id: string
  agent_id: string
  messages: Message[]
  status: 'active' | 'archived'
  created_at: string
  last_message_at?: string
}

// Document types
export interface Document {
  _id: string
  agent_id: string
  filename: string
  file_type: 'pdf' | 'docx' | 'txt'
  storage_path: string
  size_bytes: number
  uploaded_at: string
  metadata?: Record<string, any>
}

// Variable types
export interface Variables {
  [key: string]: any
}

export interface VariableSchema {
  key: string
  data_type: 'string' | 'number' | 'boolean' | 'object' | 'array'
  required?: boolean
  allowed_values?: any[]
  pattern?: string
  minimum?: number
  maximum?: number
  description?: string
}

export interface VariableHistoryEntry {
  _id: string
  scope: string
  scope_id: string
  key: string
  old_value?: any
  new_value?: any
  updated_by?: string
  updated_at: string
}

export interface VariableScope {
  system?: Variables
  organization?: Variables
  agent?: Variables
  user?: Variables
  session?: Variables
  context?: Variables
}

// MCP Server types
export type MCPTransportType = 'http' | 'stdio'

export interface MCPServer {
  _id: string
  org_id: string
  name: string
  description: string
  transport: MCPTransportType
  // HTTP transport fields
  url?: string
  headers?: Record<string, string>
  timeout: number
  // STDIO transport fields
  command?: string
  args?: string[]
  env?: Record<string, string>
  cwd?: string
  // Common fields
  enabled: boolean
  created_at: string
  updated_at: string
}

export interface CreateMCPServerRequest {
  name: string
  description: string
  transport?: MCPTransportType
  // HTTP transport fields
  url?: string
  headers?: Record<string, string>
  timeout?: number
  // STDIO transport fields
  command?: string
  args?: string[]
  env?: Record<string, string>
  cwd?: string
  // Common fields
  enabled?: boolean
}

export interface UpdateMCPServerRequest {
  name?: string
  description?: string
  transport?: MCPTransportType
  // HTTP transport fields
  url?: string
  headers?: Record<string, string>
  timeout?: number
  // STDIO transport fields
  command?: string
  args?: string[]
  env?: Record<string, string>
  cwd?: string
  // Common fields
  enabled?: boolean
}

// Advanced MCP configuration for JSON input
export interface MCPAdvancedConfig {
  type?: 'streamable' | 'sse' | 'stdio'
  // HTTP/Streamable fields
  url?: string
  headers?: Record<string, string>
  timeout?: number
  // STDIO fields
  command?: string
  args?: string[]
  env?: Record<string, string>
  cwd?: string
}

export interface MCPTool {
  name: string
  description: string
  parameters: Record<string, {
    type: string
    required: boolean
    description: string
  }>
}

export interface MCPHealthResponse {
  server_id: string
  server_name: string
  is_healthy: boolean
  message?: string
}

// API request/response types
export interface CreateAgentRequest {
  org_id: string
  name: string
  type: 'single' | 'workflow'
  system_prompt_template: string
  model_config: ModelConfig
  tools: ToolConfig[]
  tool_use_config?: ToolUseConfig
  memory_config?: MemoryConfig
  workflow?: WorkflowStep[]
  rag_enabled?: boolean
  document_ids?: string[]
  agent_variables?: Record<string, any>
  required_user_variables?: string[]
  optional_user_variables?: string[]
}

export interface UpdateAgentRequest extends Partial<CreateAgentRequest> {}

export interface ApiError {
  detail: string
}

export interface ApiResponse<T> {
  data: T
  success: boolean
}

// WebSocket message types
export interface WSChatMessage {
  message: string
  conversation_id?: string | null
  runtime_context?: Record<string, any>
}

export interface WSResponse {
  type: 'conversation_started' | 'chunk' | 'complete' | 'error'
  conversation_id?: string
  content?: string
  message?: string
}

// Workflow types (React Flow format)
export interface WorkflowNode {
  id: string
  type: string
  data: Record<string, any>
  position: { x: number; y: number }
}

export interface WorkflowEdge {
  id: string
  source: string
  target: string
  sourceHandle?: string | null
  targetHandle?: string | null
}

export interface Workflow {
  _id: string
  org_id: string
  name: string
  description: string
  nodes: WorkflowNode[]
  edges: WorkflowEdge[]
  variables: Record<string, any>
  enabled: boolean
  version: number
  created_at: string
  updated_at: string
  created_by: string
}

export interface WorkflowListItem {
  _id: string
  name: string
  description: string
  node_count: number
  enabled: boolean
  created_at: string
  updated_at: string
}

export interface CreateWorkflowRequest {
  name: string
  description?: string
  nodes: WorkflowNode[]
  edges: WorkflowEdge[]
  variables?: Record<string, any>
}

export interface UpdateWorkflowRequest {
  name?: string
  description?: string
  nodes?: WorkflowNode[]
  edges?: WorkflowEdge[]
  variables?: Record<string, any>
  enabled?: boolean
}

export interface WorkflowValidationResult {
  valid: boolean
  errors: string[]
  warnings: string[]
}

// Workflow Execution types
export interface ExecuteWorkflowRequest {
  message: string
  context?: Record<string, any>
}

export interface WorkflowStepResult {
  node_id: string
  node_type: string
  status: 'success' | 'error' | 'skipped'
  output?: string
  error?: string
  started_at: string
  completed_at: string
  duration_ms: number
}

export interface WorkflowExecutionResponse {
  execution_id: string
  workflow_id: string
  status: 'completed' | 'failed' | 'running'
  steps: WorkflowStepResult[]
  final_output?: string
  error?: string
  started_at: string
  completed_at: string
  duration_ms: number
}

export interface WorkflowExecutionListItem {
  execution_id: string
  workflow_id: string
  status: 'completed' | 'failed' | 'running'
  started_at: string
  completed_at: string
  duration_ms: number
}

// Monitoring types
export interface ExecutionStats {
  total_executions: number
  successful_executions: number
  failed_executions: number
  success_rate: number
  avg_duration_ms: number
  total_workflows: number
  active_workflows: number
  executions_today: number
  executions_this_week: number
}

export interface WorkflowStats {
  workflow_id: string
  workflow_name: string
  total_executions: number
  successful_executions: number
  failed_executions: number
  success_rate: number
  avg_duration_ms: number
  last_execution?: string
}

export interface RecentExecution {
  execution_id: string
  workflow_id: string
  workflow_name: string
  status: string
  duration_ms: number
  steps_count: number
  error?: string
  started_at: string
  completed_at: string
}

export interface ErrorLog {
  execution_id: string
  workflow_id: string
  workflow_name: string
  node_id?: string
  node_type?: string
  error_message: string
  timestamp: string
}

export interface ExecutionTrend {
  date: string
  total: number
  successful: number
  failed: number
}

export interface NodeTypeStats {
  node_type: string
  total_executions: number
  successful: number
  failed: number
  avg_duration_ms: number
}

// Provider Settings types
export interface ProviderCredential {
  api_key?: string
  base_url?: string
  enabled: boolean
  configured: boolean
  from_env: boolean
}

export interface ProviderCredentials {
  openai: ProviderCredential
  anthropic: ProviderCredential
  ollama: ProviderCredential
}

export interface ProviderCredentialUpdate {
  api_key?: string
  base_url?: string
  enabled: boolean
}

export interface ProviderCredentialsUpdate {
  openai?: ProviderCredentialUpdate
  anthropic?: ProviderCredentialUpdate
  ollama?: ProviderCredentialUpdate
}

export interface AvailableProvider {
  id: string
  name: string
  enabled: boolean
  configured: boolean
}

export interface ModelInfo {
  id: string
  name: string
  provider: string
  context_length?: number
  description?: string
}
