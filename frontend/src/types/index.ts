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
  provider: string  // Dynamic provider from LiteLLM (openai, anthropic, ollama, groq, etc.)
  model: string
  temperature: number
  max_tokens?: number
}

// LiteLLM types
export interface LiteLLMProvider {
  name: string
  configured: boolean
  description?: string
}

export interface LiteLLMProvidersResponse {
  providers: LiteLLMProvider[]
  configured: string[]
  total: number
}

export interface LiteLLMModelsResponse {
  provider: string
  models: string[]
  common: string[]
  total: number
}

export interface LiteLLMModelInfo {
  provider: string
  model: string
  model_string: string
  supports_tools: boolean
  supports_parallel_tools: boolean
  supports_streaming: boolean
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

// Workflow step types (legacy format)
export interface WorkflowStep {
  agent_id: string
  condition?: string
  tools: string[]
  output_variables: Record<string, string>
}

// =============================================================================
// Workflow Pattern Types (fast-agent patterns)
// =============================================================================

export type WorkflowPattern =
  | 'chain'
  | 'parallel'
  | 'router'
  | 'orchestrator'
  | 'evaluator_optimizer'
  | 'agents_as_tools'

export interface ChainConfig {
  sequence: string[]  // Agent IDs in execution order
  cumulative: boolean  // If true, each agent sees all previous outputs
}

export interface ParallelConfig {
  fan_out: string[]  // Agent IDs for parallel execution
  fan_in?: string  // Aggregator agent ID (optional)
  include_request: boolean  // Include original request in fan-in context
}

export interface RouterConfig {
  agents: string[]  // Agent IDs to route between
  routing_instruction?: string  // Custom instruction for routing decisions
  model?: string  // Model to use for routing (defaults to workflow model)
}

export interface OrchestratorConfig {
  agents: string[]  // Agent IDs available for orchestration
  plan_type: 'full' | 'iterative'  // 'full' plans upfront, 'iterative' plans step by step
  plan_iterations: number  // Maximum planning iterations
  instruction?: string  // Custom instruction for the orchestrator
}

export interface EvaluatorOptimizerConfig {
  generator: string  // Agent ID for content generation
  evaluator: string  // Agent ID for quality evaluation
  min_rating: 'ACCEPTABLE' | 'GOOD' | 'EXCELLENT'  // Minimum quality rating to accept
  max_refinements: number  // Maximum refinement iterations
  refinement_instruction?: string  // Custom instruction for refinement guidance
}

export interface AgentsAsToolsConfig {
  coordinator_instruction: string  // Instruction for the coordinator agent
  child_agents: string[]  // Agent IDs to expose as tools
  history_mode: 'scratch' | 'fork' | 'fork_and_merge'  // How child agents handle conversation history
  max_parallel: number  // Maximum parallel tool calls
}

export interface WorkflowConfig {
  pattern: WorkflowPattern
  chain?: ChainConfig
  parallel?: ParallelConfig
  router?: RouterConfig
  orchestrator?: OrchestratorConfig
  evaluator_optimizer?: EvaluatorOptimizerConfig
  agents_as_tools?: AgentsAsToolsConfig
  model?: string  // Model for workflow orchestration (provider.model format)
  timeout_seconds: number  // Maximum execution time for the workflow
}

// Agent types
export interface Agent {
  _id: string
  org_id: string
  name: string
  description?: string
  type: 'simple' | 'workflow'
  system_prompt_template: string
  model_config: ModelConfig
  tools: ToolConfig[]
  tool_use_config?: ToolUseConfig
  memory_config?: MemoryConfig
  workflow?: WorkflowStep[]  // Legacy sequential workflow format
  workflow_config?: WorkflowConfig  // New fast-agent workflow patterns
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
export interface MessageFeedback {
  type: 'positive' | 'negative'
  comment?: string
  created_at: string
}

export interface Message {
  id?: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
  feedback?: MessageFeedback
  regenerated?: boolean
}

export interface Conversation {
  _id: string
  user_id: string
  agent_id: string
  agent_name?: string
  title?: string
  messages: Message[]
  status: 'active' | 'archived'
  created_at: string
  last_message_at?: string
  message_count?: number
}

export interface ConversationSummary {
  _id: string
  user_id: string
  agent_id: string
  agent_name?: string
  title?: string
  status: 'active' | 'archived'
  created_at: string
  last_message_at?: string
  message_count: number
  last_message_preview?: string
}

// Document and Folder types
export interface DocumentTag {
  name: string
  color: string  // Hex color e.g. "#ef4444"
}

export interface Folder {
  _id: string
  org_id: string
  name: string
  color: string
  parent_id?: string | null
  created_at: string
  document_count: number
}

export interface Document {
  _id: string
  agent_id: string
  filename: string
  file_type: 'pdf' | 'docx' | 'txt' | 'xlsx' | 'csv'
  storage_path: string
  size_bytes: number
  uploaded_at: string
  folder_id?: string | null
  tags: DocumentTag[]
  is_favorite: boolean
  metadata?: Record<string, any>
}

export interface FolderCreate {
  name: string
  color?: string
  parent_id?: string | null
}

export interface DocumentMove {
  document_ids: string[]
  folder_id: string | null
}

export interface DocumentBulkTag {
  document_ids: string[]
  tags: DocumentTag[]
  mode: 'add' | 'replace' | 'remove'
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
  type: 'simple' | 'workflow'
  system_prompt_template: string
  model_config: ModelConfig
  tools: ToolConfig[]
  tool_use_config?: ToolUseConfig
  memory_config?: MemoryConfig
  workflow?: WorkflowStep[]  // Legacy sequential workflow format
  workflow_config?: WorkflowConfig  // New fast-agent workflow patterns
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
