/**
 * Agent Client
 *
 * Provides methods for:
 * - Agent CRUD operations
 * - Chat with agents (streaming and non-streaming)
 * - Prompt preview
 */

import { HttpClient } from "./client";
import { WebSocketClient, createChatStream } from "./websocket";
import {
  Agent,
  AgentInput,
  AgentListResponse,
  ChatEvent,
  ChatStreamOptions,
  SDKConfig,
  VariableContext,
} from "./types";

/**
 * Agent client for managing and chatting with agents
 */
export class AgentClient {
  private http: HttpClient;
  private wsClient: WebSocketClient | null = null;
  private config: SDKConfig;
  private currentAgentId: string | null = null;

  constructor(http: HttpClient, config: SDKConfig) {
    this.http = http;
    this.config = config;
  }

  // =========================================================================
  // Agent Management
  // =========================================================================

  /**
   * List accessible agents
   */
  async list(): Promise<AgentListResponse> {
    const agents = await this.http.get<Agent[]>("/api/agents");
    return {
      agents,
      total: agents.length,
    };
  }

  /**
   * Get agent by ID
   */
  async get(agentId: string): Promise<Agent> {
    return this.http.get<Agent>(`/api/agents/${agentId}`);
  }

  /**
   * Create a new agent (admin only)
   */
  async create(input: AgentInput): Promise<Agent> {
    return this.http.post<Agent>("/api/agents", {
      name: input.name,
      description: input.description,
      type: input.type || "single",
      system_prompt_template: input.systemPromptTemplate,
      model_config: {
        provider: input.modelConfig.provider,
        model: input.modelConfig.model,
        temperature: input.modelConfig.temperature,
        max_tokens: input.modelConfig.maxTokens,
      },
      tools: input.tools,
      rag_enabled: input.ragEnabled,
      document_ids: input.documentIds,
      agent_variables: input.agentVariables,
      required_user_variables: input.requiredUserVariables,
      optional_user_variables: input.optionalUserVariables,
      memory_config: input.memoryConfig,
    });
  }

  /**
   * Update an agent (admin only)
   */
  async update(agentId: string, input: Partial<AgentInput>): Promise<Agent> {
    const updateData: Record<string, unknown> = {};

    if (input.name !== undefined) updateData.name = input.name;
    if (input.description !== undefined)
      updateData.description = input.description;
    if (input.systemPromptTemplate !== undefined)
      updateData.system_prompt_template = input.systemPromptTemplate;
    if (input.modelConfig !== undefined) {
      updateData.model_config = {
        provider: input.modelConfig.provider,
        model: input.modelConfig.model,
        temperature: input.modelConfig.temperature,
        max_tokens: input.modelConfig.maxTokens,
      };
    }
    if (input.tools !== undefined) updateData.tools = input.tools;
    if (input.ragEnabled !== undefined) updateData.rag_enabled = input.ragEnabled;
    if (input.documentIds !== undefined)
      updateData.document_ids = input.documentIds;
    if (input.agentVariables !== undefined)
      updateData.agent_variables = input.agentVariables;
    if (input.requiredUserVariables !== undefined)
      updateData.required_user_variables = input.requiredUserVariables;
    if (input.optionalUserVariables !== undefined)
      updateData.optional_user_variables = input.optionalUserVariables;
    if (input.memoryConfig !== undefined)
      updateData.memory_config = input.memoryConfig;

    return this.http.put<Agent>(`/api/agents/${agentId}`, updateData);
  }

  /**
   * Delete an agent (admin only)
   */
  async delete(agentId: string): Promise<void> {
    await this.http.delete(`/api/agents/${agentId}`);
  }

  /**
   * Preview interpolated prompt with variables
   */
  async previewPrompt(
    agentId: string,
    context?: VariableContext
  ): Promise<{ prompt: string; variables: Record<string, unknown> }> {
    return this.http.post<{
      prompt: string;
      variables: Record<string, unknown>;
    }>(`/api/agents/${agentId}/preview`, { context });
  }

  // =========================================================================
  // Chat
  // =========================================================================

  /**
   * Connect to an agent for real-time chat
   */
  async connect(agentId: string): Promise<void> {
    // Determine WebSocket URL
    const wsUrl =
      this.config.wsUrl ||
      this.config.apiUrl.replace(/^http/, "ws");

    const token = this.http.getToken();
    if (!token) {
      throw new Error("No authentication token set");
    }

    // Create WebSocket client if needed
    if (!this.wsClient) {
      this.wsClient = new WebSocketClient(wsUrl, token);
    }

    await this.wsClient.connect(agentId);
    this.currentAgentId = agentId;
  }

  /**
   * Disconnect from chat
   */
  disconnect(): void {
    if (this.wsClient) {
      this.wsClient.disconnect();
      this.wsClient = null;
    }
    this.currentAgentId = null;
  }

  /**
   * Check if connected to an agent
   */
  isConnected(): boolean {
    return this.wsClient?.isConnected() ?? false;
  }

  /**
   * Get currently connected agent ID
   */
  getConnectedAgentId(): string | null {
    return this.currentAgentId;
  }

  /**
   * Send a message and receive streaming response
   *
   * @example
   * ```typescript
   * const response = await client.agents.chat(
   *   "What are my Instagram insights?",
   *   {
   *     conversationId: "conv_123",
   *     onChunk: (chunk) => process.stdout.write(chunk),
   *     onToolCall: (name, args) => console.log(`Tool: ${name}`, args),
   *   }
   * );
   * console.log("Full response:", response);
   * ```
   */
  async chat(
    message: string,
    options: ChatStreamOptions & { conversationId?: string | null } = {}
  ): Promise<string> {
    if (!this.wsClient || !this.isConnected()) {
      throw new Error("Not connected to an agent. Call connect() first.");
    }

    return this.wsClient.chat(message, options);
  }

  /**
   * Stream chat as async iterator
   *
   * @example
   * ```typescript
   * for await (const event of client.agents.stream("Hello")) {
   *   if (event.type === "chunk") {
   *     process.stdout.write(event.content || "");
   *   }
   * }
   * ```
   */
  stream(
    message: string,
    conversationId?: string | null
  ): AsyncIterable<ChatEvent> {
    if (!this.wsClient || !this.isConnected()) {
      throw new Error("Not connected to an agent. Call connect() first.");
    }

    return createChatStream(this.wsClient, message, conversationId);
  }

  /**
   * Send a message without streaming (synchronous response)
   */
  async sendMessage(
    agentId: string,
    message: string,
    options: {
      conversationId?: string | null;
      context?: Record<string, unknown>;
    } = {}
  ): Promise<{
    conversationId: string;
    response: string;
    usage?: {
      promptTokens: number;
      completionTokens: number;
      totalTokens: number;
    };
  }> {
    // Use HTTP endpoint for non-streaming
    const response = await this.http.post<{
      conversation_id: string;
      response: string;
      usage?: {
        prompt_tokens: number;
        completion_tokens: number;
        total_tokens: number;
      };
    }>(`/api/agents/${agentId}/chat`, {
      message,
      conversation_id: options.conversationId,
      context: options.context,
    });

    return {
      conversationId: response.conversation_id,
      response: response.response,
      usage: response.usage
        ? {
            promptTokens: response.usage.prompt_tokens,
            completionTokens: response.usage.completion_tokens,
            totalTokens: response.usage.total_tokens,
          }
        : undefined,
    };
  }

  // =========================================================================
  // WebSocket Event Listeners
  // =========================================================================

  /**
   * Add listener for WebSocket state changes
   */
  onStateChange(
    listener: (state: "disconnected" | "connecting" | "connected" | "reconnecting") => void
  ): () => void {
    if (!this.wsClient) {
      throw new Error("Not connected");
    }

    this.wsClient.addStateListener(listener);
    return () => this.wsClient?.removeStateListener(listener);
  }

  /**
   * Add listener for all chat events
   */
  onMessage(listener: (event: ChatEvent) => void): () => void {
    if (!this.wsClient) {
      throw new Error("Not connected");
    }

    this.wsClient.addMessageListener(listener);
    return () => this.wsClient?.removeMessageListener(listener);
  }
}
