/**
 * AI Agent Platform SDK Type Definitions
 *
 * Contains all TypeScript types for the API, including:
 * - Agent configuration and management
 * - Chat and conversation handling
 * - User and organization data
 * - Workflow execution
 * - Usage and cost tracking
 */

// ============================================================================
// Configuration Types
// ============================================================================

/**
 * SDK configuration options
 */
export interface SDKConfig {
  /** Base URL for the API (e.g., "https://api.example.com") */
  apiUrl: string;
  /** WebSocket URL (defaults to apiUrl with ws:// protocol) */
  wsUrl?: string;
  /** Authentication token (JWT) */
  token?: string;
  /** Callback when token expires - return new token */
  onTokenExpired?: () => Promise<string>;
  /** Request timeout in milliseconds (default: 30000) */
  timeout?: number;
  /** Enable debug logging */
  debug?: boolean;
}

/**
 * Authentication state
 */
export interface AuthState {
  token: string;
  expiresAt?: Date;
  userId?: string;
  orgId?: string;
}

// ============================================================================
// User & Organization Types
// ============================================================================

/**
 * User profile
 */
export interface User {
  id: string;
  email: string;
  name?: string;
  picture?: string;
  orgId: string;
  role: "admin" | "user";
  agentAccess: string[];
  profileMappings?: Record<string, string>;
  createdAt: string;
  lastLogin?: string;
}

/**
 * Organization
 */
export interface Organization {
  id: string;
  name: string;
  settings?: {
    timezone?: string;
    defaultLanguage?: string;
  };
  createdAt: string;
}

// ============================================================================
// Agent Types
// ============================================================================

/**
 * Model configuration for an agent
 */
export interface ModelConfig {
  /** Provider name (openai, anthropic, ollama, etc.) */
  provider: string;
  /** Model name (gpt-4, claude-3-opus, etc.) */
  model: string;
  /** Sampling temperature (0.0 - 2.0) */
  temperature?: number;
  /** Maximum tokens to generate */
  maxTokens?: number;
}

/**
 * Tool configuration
 */
export interface ToolConfig {
  /** Tool type (mcp_server, function, api) */
  type: "mcp_server" | "function" | "api";
  /** Tool name */
  name: string;
  /** Tool-specific configuration */
  config: Record<string, unknown>;
}

/**
 * Memory configuration for conversation context
 */
export interface MemoryConfig {
  /** Include system prompt in context */
  includeSystem?: boolean;
  /** Number of messages to include in context */
  windowSize?: number;
}

/**
 * Agent definition
 */
export interface Agent {
  id: string;
  orgId: string;
  name: string;
  description?: string;
  type: "single" | "workflow";
  systemPromptTemplate: string;
  modelConfig: ModelConfig;
  tools?: ToolConfig[];
  ragEnabled?: boolean;
  documentIds?: string[];
  agentVariables?: Record<string, unknown>;
  requiredUserVariables?: string[];
  optionalUserVariables?: string[];
  memoryConfig?: MemoryConfig;
  createdAt: string;
  createdBy: string;
}

/**
 * Agent creation/update request
 */
export interface AgentInput {
  name: string;
  description?: string;
  type?: "single" | "workflow";
  systemPromptTemplate: string;
  modelConfig: ModelConfig;
  tools?: ToolConfig[];
  ragEnabled?: boolean;
  documentIds?: string[];
  agentVariables?: Record<string, unknown>;
  requiredUserVariables?: string[];
  optionalUserVariables?: string[];
  memoryConfig?: MemoryConfig;
}

/**
 * Agent list response
 */
export interface AgentListResponse {
  agents: Agent[];
  total: number;
}

// ============================================================================
// Conversation & Message Types
// ============================================================================

/**
 * Message in a conversation
 */
export interface Message {
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: string;
  metadata?: Record<string, unknown>;
}

/**
 * Conversation
 */
export interface Conversation {
  id: string;
  userId: string;
  agentId: string;
  messages: Message[];
  status: "active" | "archived";
  createdAt: string;
  lastMessageAt?: string;
}

/**
 * Conversation list response
 */
export interface ConversationListResponse {
  conversations: Conversation[];
  total: number;
}

// ============================================================================
// Chat Types
// ============================================================================

/**
 * Chat request
 */
export interface ChatRequest {
  /** Message content */
  message: string;
  /** Existing conversation ID (null for new conversation) */
  conversationId?: string | null;
  /** Runtime context variables */
  context?: Record<string, unknown>;
}

/**
 * Chat response (non-streaming)
 */
export interface ChatResponse {
  conversationId: string;
  message: Message;
  usage?: {
    promptTokens: number;
    completionTokens: number;
    totalTokens: number;
  };
}

/**
 * Streaming chat event types
 */
export type ChatEventType =
  | "conversation_started"
  | "chunk"
  | "tool_call_start"
  | "tool_call_end"
  | "thinking"
  | "complete"
  | "error";

/**
 * Streaming chat event
 *
 * Different event types contain different fields:
 * - conversation_started: conversationId
 * - chunk: content, conversationId
 * - tool_call_start: toolName, toolArguments, toolCallId, conversationId
 * - tool_call_end: toolName, toolResult, toolCallId, conversationId
 * - thinking: content, conversationId
 * - complete: conversationId
 * - error: error, conversationId
 */
export interface ChatEvent {
  type: ChatEventType;
  conversationId?: string;
  content?: string;
  toolName?: string;
  toolArguments?: Record<string, unknown>;
  toolResult?: unknown;
  toolCallId?: string;
  error?: string;
}

/**
 * Chat stream options
 */
export interface ChatStreamOptions {
  /** Called when conversation starts */
  onStart?: (conversationId: string) => void;
  /** Called for each content chunk */
  onChunk?: (content: string) => void;
  /** Called when a tool execution starts */
  onToolCallStart?: (toolName: string, args: Record<string, unknown>, toolCallId?: string) => void;
  /** Called when a tool execution completes */
  onToolCallEnd?: (toolName: string, result: unknown, toolCallId?: string) => void;
  /** Called when agent is thinking/processing */
  onThinking?: (message?: string) => void;
  /** Called when streaming completes */
  onComplete?: (conversationId: string) => void;
  /** Called on error */
  onError?: (error: Error) => void;
}

// ============================================================================
// Workflow Types
// ============================================================================

/**
 * Workflow step definition
 */
export interface WorkflowStep {
  id: string;
  agentId: string;
  condition?: string;
  tools?: string[];
  outputVariables?: Record<string, string>;
}

/**
 * Workflow definition
 */
export interface Workflow {
  id: string;
  orgId: string;
  name: string;
  description?: string;
  steps: WorkflowStep[];
  enabled: boolean;
  createdAt: string;
  updatedAt: string;
}

/**
 * Workflow execution status
 */
export type WorkflowExecutionStatus =
  | "pending"
  | "running"
  | "completed"
  | "failed";

/**
 * Workflow execution result
 */
export interface WorkflowExecution {
  id: string;
  workflowId: string;
  status: WorkflowExecutionStatus;
  input: Record<string, unknown>;
  output?: Record<string, unknown>;
  steps: {
    stepId: string;
    status: "success" | "error" | "skipped";
    output?: unknown;
    error?: string;
    durationMs?: number;
  }[];
  startedAt: string;
  completedAt?: string;
  durationMs?: number;
  error?: string;
}

/**
 * Workflow trigger request
 */
export interface WorkflowTriggerRequest {
  input?: Record<string, unknown>;
  context?: Record<string, unknown>;
}

// ============================================================================
// Document Types
// ============================================================================

/**
 * Document metadata
 */
export interface Document {
  id: string;
  agentId: string;
  filename: string;
  fileType: string;
  sizeBytes: number;
  uploadedAt: string;
  metadata?: Record<string, unknown>;
}

/**
 * Document upload response
 */
export interface DocumentUploadResponse {
  id: string;
  filename: string;
  sizeBytes: number;
  chunksCreated: number;
}

// ============================================================================
// Usage & Cost Types
// ============================================================================

/**
 * Cost summary
 */
export interface CostSummary {
  totalCostUsd: number;
  totalRequests: number;
  totalTokens: number;
  promptTokens: number;
  completionTokens: number;
  successfulRequests: number;
  failedRequests: number;
  avgLatencyMs?: number;
}

/**
 * Usage summary with breakdowns
 */
export interface UsageSummary {
  periodStart: string;
  periodEnd: string;
  summary: CostSummary;
  byProvider: Record<string, CostSummary>;
  byModel: Record<string, CostSummary>;
}

/**
 * User usage summary
 */
export interface UserUsageSummary {
  userId: string;
  userEmail?: string;
  userName?: string;
  summary: CostSummary;
}

/**
 * Agent usage summary
 */
export interface AgentUsageSummary {
  agentId: string;
  agentName?: string;
  summary: CostSummary;
}

/**
 * Daily usage data point
 */
export interface DailyUsage {
  date: string;
  costUsd: number;
  requests: number;
  tokens: number;
}

/**
 * Budget configuration
 */
export interface BudgetConfig {
  monthlyLimitUsd?: number;
  dailyLimitUsd?: number;
  alertThresholdPercent: number;
  enabled: boolean;
}

/**
 * Budget status
 */
export interface BudgetStatus {
  monthlyLimitUsd?: number;
  monthlyUsedUsd: number;
  monthlyRemainingUsd?: number;
  monthlyPercentUsed?: number;
  dailyLimitUsd?: number;
  dailyUsedUsd: number;
  dailyRemainingUsd?: number;
  dailyPercentUsed?: number;
  alertTriggered: boolean;
}

// ============================================================================
// Variable Types
// ============================================================================

/**
 * Variable scope
 */
export type VariableScope =
  | "system"
  | "organization"
  | "agent"
  | "user"
  | "session"
  | "context";

/**
 * Variable definition
 */
export interface Variable {
  key: string;
  value: unknown;
  scope: VariableScope;
  description?: string;
  secret?: boolean;
}

/**
 * Variable context for interpolation
 */
export interface VariableContext {
  system?: Record<string, unknown>;
  organization?: Record<string, unknown>;
  agent?: Record<string, unknown>;
  user?: Record<string, unknown>;
  session?: Record<string, unknown>;
  context?: Record<string, unknown>;
}

// ============================================================================
// LLM Types
// ============================================================================

/**
 * LLM provider info
 */
export interface ProviderInfo {
  name: string;
  configured: boolean;
  description?: string;
}

/**
 * Model info
 */
export interface ModelInfo {
  provider: string;
  model: string;
  modelString: string;
  supportsTools: boolean;
  supportsParallelTools: boolean;
  supportsStreaming: boolean;
  maxTokens?: number;
}

/**
 * Completion request
 */
export interface CompletionRequest {
  provider: string;
  model: string;
  messages: Array<{
    role: "user" | "assistant" | "system";
    content: string;
  }>;
  temperature?: number;
  maxTokens?: number;
  tools?: unknown[];
  stream?: boolean;
}

/**
 * Completion response
 */
export interface CompletionResponse {
  id: string;
  model: string;
  choices: Array<{
    index: number;
    message: {
      role: string;
      content: string;
      toolCalls?: Array<{
        id: string;
        type: string;
        function: {
          name: string;
          arguments: string;
        };
      }>;
    };
    finishReason: string;
  }>;
  usage?: {
    promptTokens: number;
    completionTokens: number;
    totalTokens: number;
  };
}

// ============================================================================
// Error Types
// ============================================================================

/**
 * API error response
 */
export interface APIError {
  status: number;
  message: string;
  detail?: string;
  code?: string;
}

/**
 * SDK error class
 */
export class SDKError extends Error {
  public readonly status: number;
  public readonly code?: string;
  public readonly detail?: string;

  constructor(message: string, status: number, code?: string, detail?: string) {
    super(message);
    this.name = "SDKError";
    this.status = status;
    this.code = code;
    this.detail = detail;
  }

  static fromAPIError(error: APIError): SDKError {
    return new SDKError(error.message, error.status, error.code, error.detail);
  }
}

// ============================================================================
// Pagination Types
// ============================================================================

/**
 * Pagination parameters
 */
export interface PaginationParams {
  page?: number;
  limit?: number;
  sortBy?: string;
  sortOrder?: "asc" | "desc";
}

/**
 * Paginated response
 */
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  totalPages: number;
}

// ============================================================================
// Event Types
// ============================================================================

/**
 * SDK event types
 */
export type SDKEventType =
  | "connected"
  | "disconnected"
  | "error"
  | "token_refreshed";

/**
 * SDK event listener
 */
export type SDKEventListener = (event: {
  type: SDKEventType;
  data?: unknown;
}) => void;
