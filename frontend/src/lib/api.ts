import {
  Agent,
  CreateAgentRequest,
  UpdateAgentRequest,
  User,
  Conversation,
  Document,
  Folder,
  Variables,
  ApiError,
  MCPServer,
  CreateMCPServerRequest,
  UpdateMCPServerRequest,
  MCPTool,
  MCPHealthResponse,
  ExecuteWorkflowRequest,
  WorkflowExecutionResponse,
  WorkflowExecutionListItem,
  ExecutionStats,
  WorkflowStats,
  RecentExecution,
  ErrorLog,
  ExecutionTrend,
  NodeTypeStats,
  LiteLLMProvidersResponse,
  LiteLLMModelsResponse,
  LiteLLMModelInfo,
} from '@/types'
import * as types from '@/types'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

class ApiClient {
  private baseUrl: string
  private token: string | null = null
  private accessToken: string | null = null

  constructor(baseUrl: string = API_URL) {
    this.baseUrl = baseUrl
  }

  setToken(token: string) {
    this.token = token
  }

  setAccessToken(token: string) {
    this.accessToken = token
  }

  clearToken() {
    this.token = null
    this.accessToken = null
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`
    const headers = new Headers(options.headers || {})
    headers.set('Content-Type', 'application/json')

    if (this.token) {
      headers.set('Authorization', `Bearer ${this.token}`)
    }

    if (this.accessToken) {
      // Provide opaque access token separately for servers that need to validate at_hash
      headers.set('X-Access-Token', this.accessToken)
    }

    const response = await fetch(url, {
      ...options,
      headers,
    })

    if (!response.ok) {
      if (response.status === 401) {
        this.clearToken()
        if (typeof window !== 'undefined') {
          window.location.href = '/api/auth/signin/logto'
        }
      }

      const error: ApiError = await response.json().catch(() => ({
        detail: 'An error occurred',
      }))
      throw new Error(error.detail || `HTTP error! status: ${response.status}`)
    }

    // Handle empty responses (204 No Content)
    if (response.status === 204) {
      return null as T
    }

    return response.json()
  }

  async get<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'GET' })
  }

  // User endpoints
  async syncUser(orgId: string, userInfo?: Record<string, any>): Promise<User> {
    return this.request<User>('/api/users/sync', {
      method: 'POST',
      body: JSON.stringify({ org_id: orgId, user_info: userInfo || {} }),
    })
  }

  async getCurrentUser(): Promise<User> {
    return this.request<User>('/api/users/me')
  }

  // Agent endpoints
  async getAgents(): Promise<Agent[]> {
    return this.request<Agent[]>('/api/agents')
  }

  async getAgent(id: string): Promise<Agent> {
    return this.request<Agent>(`/api/agents/${id}`)
  }

  async createAgent(data: CreateAgentRequest): Promise<Agent> {
    return this.request<Agent>('/api/agents', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async updateAgent(id: string, data: UpdateAgentRequest): Promise<Agent> {
    return this.request<Agent>(`/api/agents/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  }

  async deleteAgent(id: string): Promise<void> {
    return this.request<void>(`/api/agents/${id}`, {
      method: 'DELETE',
    })
  }

  async previewAgentPrompt(
    id: string,
    context?: Record<string, any>
  ): Promise<{ prompt: string }> {
    return this.request<{ prompt: string }>(`/api/agents/${id}/preview`, {
      method: 'POST',
      body: JSON.stringify({ context: context || {} }),
    })
  }

  // Conversation endpoints
  async getConversations(params?: {
    agent_id?: string
    status?: 'active' | 'archived'
    search?: string
    limit?: number
    skip?: number
  }): Promise<types.ConversationSummary[]> {
    const searchParams = new URLSearchParams()
    if (params?.agent_id) searchParams.set('agent_id', params.agent_id)
    if (params?.status) searchParams.set('status', params.status)
    if (params?.search) searchParams.set('search', params.search)
    if (params?.limit) searchParams.set('limit', params.limit.toString())
    if (params?.skip) searchParams.set('skip', params.skip.toString())
    const query = searchParams.toString()
    return this.request<types.ConversationSummary[]>(`/api/conversations${query ? `?${query}` : ''}`)
  }

  async getConversation(id: string): Promise<Conversation> {
    return this.request<Conversation>(`/api/conversations/${id}`)
  }

  async updateConversation(id: string, data: { title?: string; status?: 'active' | 'archived' }): Promise<Conversation> {
    return this.request<Conversation>(`/api/conversations/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    })
  }

  async deleteConversation(id: string): Promise<void> {
    return this.request<void>(`/api/conversations/${id}`, {
      method: 'DELETE',
    })
  }

  async addMessageFeedback(
    conversationId: string,
    messageId: string,
    feedbackType: 'positive' | 'negative',
    comment?: string
  ): Promise<void> {
    return this.request<void>(`/api/conversations/${conversationId}/feedback`, {
      method: 'POST',
      body: JSON.stringify({
        message_id: messageId,
        feedback_type: feedbackType,
        comment,
      }),
    })
  }

  async removeMessageFeedback(conversationId: string, messageId: string): Promise<void> {
    return this.request<void>(`/api/conversations/${conversationId}/feedback/${messageId}`, {
      method: 'DELETE',
    })
  }

  // Document endpoints
  async getDocuments(): Promise<Document[]> {
    return this.request<Document[]>('/api/documents')
  }

  async uploadDocument(agentId: string, file: File): Promise<Document> {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('agent_id', agentId)

    const url = `${this.baseUrl}/api/documents`
    const headers = new Headers()

    if (this.token) {
      headers.set('Authorization', `Bearer ${this.token}`)
    }

    if (this.accessToken) {
      headers.set('X-Access-Token', this.accessToken)
    }

    const response = await fetch(url, {
      method: 'POST',
      headers,
      body: formData,
    })

    if (!response.ok) {
      const error: ApiError = await response.json().catch(() => ({
        detail: 'Upload failed',
      }))
      throw new Error(error.detail)
    }

    return response.json()
  }

  async deleteDocument(id: string): Promise<void> {
    return this.request<void>(`/api/documents/${id}`, {
      method: 'DELETE',
    })
  }

  async updateDocument(id: string, data: {
    filename?: string
    folder_id?: string | null
    tags?: { name: string; color: string }[]
    is_favorite?: boolean
  }): Promise<Document> {
    return this.request<Document>(`/api/documents/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  }

  async toggleDocumentFavorite(id: string): Promise<Document> {
    return this.request<Document>(`/api/documents/${id}/favorite`, {
      method: 'PUT',
    })
  }

  async moveDocuments(documentIds: string[], folderId: string | null): Promise<Document[]> {
    return this.request<Document[]>('/api/documents/move', {
      method: 'POST',
      body: JSON.stringify({ document_ids: documentIds, folder_id: folderId }),
    })
  }

  async bulkTagDocuments(
    documentIds: string[],
    tags: { name: string; color: string }[],
    mode: 'add' | 'replace' | 'remove' = 'add'
  ): Promise<Document[]> {
    return this.request<Document[]>('/api/documents/tags', {
      method: 'POST',
      body: JSON.stringify({ document_ids: documentIds, tags, mode }),
    })
  }

  async getFavoriteDocuments(): Promise<Document[]> {
    return this.request<Document[]>('/api/documents/favorites')
  }

  async getRecentDocuments(limit: number = 10): Promise<Document[]> {
    return this.request<Document[]>(`/api/documents/recent?limit=${limit}`)
  }

  // Folder endpoints
  async getFolders(parentId?: string | null): Promise<Folder[]> {
    const query = parentId ? `?parent_id=${parentId}` : ''
    return this.request<Folder[]>(`/api/folders${query}`)
  }

  async getAllFolders(): Promise<Folder[]> {
    return this.request<Folder[]>('/api/folders/all')
  }

  async createFolder(data: { name: string; color?: string; parent_id?: string | null }): Promise<Folder> {
    return this.request<Folder>('/api/folders', {
      method: 'POST',
      body: JSON.stringify({ ...data, org_id: 'current' }),  // Backend gets org from auth
    })
  }

  async updateFolder(id: string, data: { name?: string; color?: string; parent_id?: string | null }): Promise<Folder> {
    return this.request<Folder>(`/api/folders/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  }

  async deleteFolder(id: string, moveToRoot: boolean = true): Promise<void> {
    return this.request<void>(`/api/folders/${id}?move_to_root=${moveToRoot}`, {
      method: 'DELETE',
    })
  }

  async getFolderPath(id: string): Promise<Folder[]> {
    return this.request<Folder[]>(`/api/folders/${id}/path`)
  }

  // Variable endpoints
  async getUserVariables(): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>('/api/variables/user/me')
    return response.variables
  }

  async updateUserVariables(variables: Variables): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>('/api/variables/user/me', {
      method: 'PUT',
      body: JSON.stringify({ variables, merge: true }),
    })
    return response.variables
  }

  async getAgentVariables(agentId: string): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>(`/api/variables/agent/${agentId}`)
    return response.variables
  }

  async updateAgentVariables(
    agentId: string,
    variables: Variables
  ): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>(`/api/variables/agent/${agentId}`, {
      method: 'PUT',
      body: JSON.stringify({ variables, merge: true }),
    })
    return response.variables
  }

  async getSessionVariables(sessionId: string): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>(`/api/variables/session/${sessionId}`)
    return response.variables
  }

  async updateSessionVariables(
    sessionId: string,
    variables: Variables
  ): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>(`/api/variables/session/${sessionId}`, {
      method: 'PUT',
      body: JSON.stringify({ variables, merge: true }),
    })
    return response.variables
  }

  async getContextVariables(contextId: string): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>(`/api/variables/context/${contextId}`)
    return response.variables
  }

  async updateContextVariables(
    contextId: string,
    variables: Variables
  ): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>(`/api/variables/context/${contextId}`, {
      method: 'PUT',
      body: JSON.stringify({ variables, merge: true }),
    })
    return response.variables
  }

  // Get all variable scopes with computed values
  async getAllVariables(
    organizationId?: string,
    agentId?: string,
    userId?: string,
    sessionId?: string,
    contextId?: string
  ): Promise<{
    system: Variables
    organization: Variables
    agent: Variables
    user: Variables
    session: Variables
    context: Variables
  }> {
    const params = new URLSearchParams()
    if (organizationId) params.append('org_id', organizationId)
    if (agentId) params.append('agent_id', agentId)
    if (userId) params.append('user_id', userId)
    if (sessionId) params.append('session_id', sessionId)
    if (contextId) params.append('context_id', contextId)

    const response = await this.request<{
      system: types.VariableScope
      organization: types.VariableScope
      agent: types.VariableScope
      user: types.VariableScope
      session: types.VariableScope
      context: types.VariableScope
    }>(`/api/variables/all?${params.toString()}`)

    return response
  }

  async getOrganizationVariables(): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>('/api/variables/organization')
    return response.variables
  }

  async updateOrganizationVariables(variables: Variables): Promise<Variables> {
    const response = await this.request<{ variables: Variables }>('/api/variables/organization', {
      method: 'PUT',
      body: JSON.stringify({ variables, merge: true }),
    })
    return response.variables
  }

  // Health check
  async healthCheck(): Promise<{ status: string }> {
    return this.request<{ status: string }>('/health')
  }

  // MCP Server endpoints
  async getMCPServers(): Promise<MCPServer[]> {
    return this.request<MCPServer[]>('/api/mcp/servers')
  }

  async getMCPServer(id: string): Promise<MCPServer> {
    return this.request<MCPServer>(`/api/mcp/servers/${id}`)
  }

  async createMCPServer(data: CreateMCPServerRequest): Promise<MCPServer> {
    return this.request<MCPServer>('/api/mcp/servers', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async updateMCPServer(
    id: string,
    data: UpdateMCPServerRequest
  ): Promise<MCPServer> {
    return this.request<MCPServer>(`/api/mcp/servers/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  }

  async deleteMCPServer(id: string): Promise<void> {
    return this.request<void>(`/api/mcp/servers/${id}`, {
      method: 'DELETE',
    })
  }

  async getMCPServerTools(
    serverId: string,
    forceRefresh = false
  ): Promise<MCPTool[]> {
    return this.request<MCPTool[]>(
      `/api/mcp/servers/${serverId}/tools?force_refresh=${forceRefresh}`
    )
  }

  async checkMCPServerHealth(serverId: string): Promise<MCPHealthResponse> {
    return this.request<MCPHealthResponse>(`/api/mcp/servers/${serverId}/health`)
  }

  async checkAllMCPServersHealth(): Promise<MCPHealthResponse[]> {
    return this.request<MCPHealthResponse[]>('/api/mcp/servers/batch-health', {
      method: 'POST',
    })
  }

  // Workflow methods
  async getWorkflows(): Promise<types.WorkflowListItem[]> {
    return this.request<types.WorkflowListItem[]>('/api/workflows')
  }

  async getWorkflow(id: string): Promise<types.Workflow> {
    return this.request<types.Workflow>(`/api/workflows/${id}`)
  }

  async createWorkflow(data: types.CreateWorkflowRequest): Promise<types.Workflow> {
    return this.request<types.Workflow>('/api/workflows', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async updateWorkflow(
    id: string,
    data: types.UpdateWorkflowRequest
  ): Promise<types.Workflow> {
    return this.request<types.Workflow>(`/api/workflows/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  }

  async deleteWorkflow(id: string): Promise<void> {
    await this.request<void>(`/api/workflows/${id}`, {
      method: 'DELETE',
    })
  }

  async duplicateWorkflow(id: string): Promise<types.Workflow> {
    return this.request<types.Workflow>(`/api/workflows/${id}/duplicate`, {
      method: 'POST',
    })
  }

  async validateWorkflow(id: string): Promise<types.WorkflowValidationResult> {
    return this.request<types.WorkflowValidationResult>(
      `/api/workflows/${id}/validate`,
      {
        method: 'POST',
      }
    )
  }

  // Workflow execution methods
  async executeWorkflow(
    workflowId: string,
    data: ExecuteWorkflowRequest
  ): Promise<WorkflowExecutionResponse> {
    return this.request<WorkflowExecutionResponse>(
      `/api/workflows/${workflowId}/execute`,
      {
        method: 'POST',
        body: JSON.stringify(data),
      }
    )
  }

  async getWorkflowExecutions(
    workflowId: string,
    limit = 20,
    skip = 0
  ): Promise<WorkflowExecutionListItem[]> {
    return this.request<WorkflowExecutionListItem[]>(
      `/api/workflows/${workflowId}/executions?limit=${limit}&skip=${skip}`
    )
  }

  async getWorkflowExecution(
    executionId: string
  ): Promise<WorkflowExecutionResponse> {
    return this.request<WorkflowExecutionResponse>(
      `/api/workflows/executions/${executionId}`
    )
  }

  // Monitoring endpoints
  async getExecutionStats(): Promise<ExecutionStats> {
    return this.request<ExecutionStats>('/api/monitoring/stats')
  }

  async getWorkflowStats(limit = 10): Promise<WorkflowStats[]> {
    return this.request<WorkflowStats[]>(`/api/monitoring/workflows?limit=${limit}`)
  }

  async getRecentExecutions(
    limit = 50,
    status?: string,
    workflowId?: string
  ): Promise<RecentExecution[]> {
    const params = new URLSearchParams({ limit: String(limit) })
    if (status) params.append('status', status)
    if (workflowId) params.append('workflow_id', workflowId)
    return this.request<RecentExecution[]>(`/api/monitoring/executions?${params}`)
  }

  async getErrorLogs(limit = 50, workflowId?: string): Promise<ErrorLog[]> {
    const params = new URLSearchParams({ limit: String(limit) })
    if (workflowId) params.append('workflow_id', workflowId)
    return this.request<ErrorLog[]>(`/api/monitoring/errors?${params}`)
  }

  async getExecutionTrends(days = 7): Promise<ExecutionTrend[]> {
    return this.request<ExecutionTrend[]>(`/api/monitoring/trends?days=${days}`)
  }

  async getNodeTypeStats(): Promise<NodeTypeStats[]> {
    return this.request<NodeTypeStats[]>('/api/monitoring/node-stats')
  }

  // Settings / Provider credentials methods
  async getProviderCredentials(workspaceId?: string): Promise<types.ProviderCredentials> {
    const params = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : ''
    return this.request<types.ProviderCredentials>(`/api/settings/providers${params}`)
  }

  async updateProviderCredentials(
    data: types.ProviderCredentialsUpdate,
    workspaceId?: string
  ): Promise<types.ProviderCredentials> {
    const params = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : ''
    return this.request<types.ProviderCredentials>(`/api/settings/providers${params}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  }

  async getAvailableProviders(workspaceId?: string): Promise<types.AvailableProvider[]> {
    const params = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : ''
    return this.request<types.AvailableProvider[]>(`/api/settings/providers/available${params}`)
  }

  async getProviderModels(provider: string, workspaceId?: string): Promise<types.ModelInfo[]> {
    const params = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : ''
    return this.request<types.ModelInfo[]>(`/api/providers/${provider}/models${params}`)
  }

  async getVariableDefinitions(scope: string, scopeId: string) {
    return this.request<{ schemas: types.VariableSchema[] }>(
      `/api/variables/definitions/${scope}/${scopeId}`
    )
  }

  async updateVariableDefinitions(scope: string, scopeId: string, schemas: types.VariableSchema[]) {
    return this.request<{ schemas: types.VariableSchema[] }>(
      `/api/variables/definitions/${scope}/${scopeId}`,
      {
        method: 'PUT',
        body: JSON.stringify({ schemas }),
      }
    )
  }

  async getVariableHistory(scope: string, scopeId: string, limit = 100) {
    const params = new URLSearchParams({ scope, scope_id: scopeId, limit: String(limit) })
    return this.request<{ history: types.VariableHistoryEntry[] }>(
      `/api/variables/history?${params.toString()}`
    )
  }

  // LiteLLM API methods
  async getLiteLLMProviders(): Promise<LiteLLMProvidersResponse> {
    return this.request<LiteLLMProvidersResponse>('/api/llm/providers')
  }

  async getLiteLLMModels(provider: string): Promise<LiteLLMModelsResponse> {
    return this.request<LiteLLMModelsResponse>(`/api/llm/models/${encodeURIComponent(provider)}`)
  }

  async getLiteLLMModelInfo(provider: string, model: string): Promise<LiteLLMModelInfo> {
    const params = new URLSearchParams({ provider, model })
    return this.request<LiteLLMModelInfo>(`/api/llm/model/info?${params.toString()}`)
  }

  async getLiteLLMHealth(): Promise<{
    status: string
    litellm_version: string
    use_litellm: boolean
    configured_providers: string[]
    router_configured: boolean
  }> {
    return this.request('/api/llm/health')
  }
}

export const apiClient = new ApiClient()
