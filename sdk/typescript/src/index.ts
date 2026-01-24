/**
 * AI Agent Platform TypeScript SDK
 *
 * A comprehensive SDK for interacting with the AI Agent Platform.
 *
 * @example
 * ```typescript
 * import { AgentPlatformSDK } from '@your-company/agent-sdk';
 *
 * const sdk = new AgentPlatformSDK({
 *   apiUrl: 'https://api.your-platform.com',
 *   wsUrl: 'wss://api.your-platform.com',
 * });
 *
 * // Authenticate
 * sdk.setToken(accessToken);
 *
 * // Use the SDK
 * const agents = await sdk.agents.list();
 * const stream = sdk.agents.chat('agent-id', 'Hello!');
 * for await (const event of stream) {
 *   console.log(event);
 * }
 * ```
 */

import { HttpClient } from "./client";
import { WebSocketClient } from "./websocket";
import { AgentsClient } from "./agents";
import { ConversationsClient } from "./conversations";
import { WorkflowsClient } from "./workflows";
import { UsageClient } from "./usage";
import { DocumentsClient } from "./documents";
import { LLMClient } from "./llm";
import { VariablesClient } from "./variables";
import { SDKConfig, AuthState, SDKError } from "./types";

// Re-export all types
export * from "./types";

// Re-export individual clients for advanced usage
export { HttpClient } from "./client";
export { WebSocketClient } from "./websocket";
export { AgentsClient } from "./agents";
export { ConversationsClient } from "./conversations";
export { WorkflowsClient } from "./workflows";
export { UsageClient } from "./usage";
export { DocumentsClient } from "./documents";
export { LLMClient } from "./llm";
export { VariablesClient } from "./variables";

/**
 * Main SDK class that provides access to all platform features
 */
export class AgentPlatformSDK {
  private config: SDKConfig;
  private httpClient: HttpClient;
  private wsClient: WebSocketClient;
  private authState: AuthState;

  /** Agent management and chat */
  public readonly agents: AgentsClient;

  /** Conversation history and management */
  public readonly conversations: ConversationsClient;

  /** Workflow management and execution */
  public readonly workflows: WorkflowsClient;

  /** Usage tracking and cost management */
  public readonly usage: UsageClient;

  /** Document management and RAG */
  public readonly documents: DocumentsClient;

  /** Direct LLM access */
  public readonly llm: LLMClient;

  /** Variable management across scopes */
  public readonly variables: VariablesClient;

  /**
   * Create a new SDK instance
   *
   * @param config - SDK configuration
   * @param initialToken - Optional initial access token
   *
   * @example
   * ```typescript
   * const sdk = new AgentPlatformSDK({
   *   apiUrl: 'https://api.example.com',
   *   wsUrl: 'wss://api.example.com',
   *   timeout: 30000,
   *   onTokenExpired: async () => {
   *     // Refresh token logic
   *     return newToken;
   *   }
   * });
   * ```
   */
  constructor(config: SDKConfig, initialToken?: string) {
    this.config = {
      timeout: 30000,
      maxReconnectAttempts: 5,
      reconnectDelay: 1000,
      ...config,
    };

    this.authState = {
      token: initialToken || null,
      expiresAt: null,
      isAuthenticated: !!initialToken,
    };

    // Initialize HTTP client
    this.httpClient = new HttpClient(this.config, this.authState);

    // Initialize WebSocket client
    this.wsClient = new WebSocketClient(this.config, this.authState);

    // Initialize API clients
    this.agents = new AgentsClient(this.httpClient, this.wsClient);
    this.conversations = new ConversationsClient(this.httpClient);
    this.workflows = new WorkflowsClient(this.httpClient);
    this.usage = new UsageClient(this.httpClient);
    this.documents = new DocumentsClient(this.httpClient);
    this.llm = new LLMClient(this.httpClient);
    this.variables = new VariablesClient(this.httpClient);
  }

  /**
   * Set the authentication token
   *
   * @param token - JWT access token
   * @param expiresAt - Optional token expiration date
   */
  setToken(token: string, expiresAt?: Date): void {
    this.authState.token = token;
    this.authState.expiresAt = expiresAt || null;
    this.authState.isAuthenticated = true;
  }

  /**
   * Clear the authentication token
   */
  clearToken(): void {
    this.authState.token = null;
    this.authState.expiresAt = null;
    this.authState.isAuthenticated = false;
  }

  /**
   * Check if the SDK is authenticated
   */
  get isAuthenticated(): boolean {
    if (!this.authState.isAuthenticated || !this.authState.token) {
      return false;
    }

    // Check if token is expired
    if (this.authState.expiresAt && new Date() >= this.authState.expiresAt) {
      return false;
    }

    return true;
  }

  /**
   * Get the current access token
   */
  get token(): string | null {
    return this.authState.token;
  }

  /**
   * Check API health
   */
  async healthCheck(): Promise<{ status: string; version?: string }> {
    return this.httpClient.get<{ status: string; version?: string }>("/health");
  }

  /**
   * Get detailed API health status
   */
  async detailedHealth(): Promise<{
    status: string;
    version: string;
    databases: Record<string, { status: string; latency_ms?: number }>;
    llm?: {
      use_litellm: boolean;
      router_configured: boolean;
      configured_providers: string[];
    };
  }> {
    return this.httpClient.get("/health/detailed");
  }

  /**
   * Disconnect all active connections
   */
  disconnect(): void {
    this.wsClient.disconnect();
  }

  /**
   * Get SDK version
   */
  static get version(): string {
    return "1.0.0";
  }
}

// Default export
export default AgentPlatformSDK;

/**
 * Create a new SDK instance (factory function)
 *
 * @param config - SDK configuration
 * @param initialToken - Optional initial access token
 * @returns AgentPlatformSDK instance
 *
 * @example
 * ```typescript
 * import { createSDK } from '@your-company/agent-sdk';
 *
 * const sdk = createSDK({
 *   apiUrl: 'https://api.example.com',
 *   wsUrl: 'wss://api.example.com',
 * }, accessToken);
 * ```
 */
export function createSDK(
  config: SDKConfig,
  initialToken?: string
): AgentPlatformSDK {
  return new AgentPlatformSDK(config, initialToken);
}

/**
 * Quick setup for common use cases
 */
export const SDK = {
  /**
   * Create SDK for development environment
   */
  development(token?: string): AgentPlatformSDK {
    return new AgentPlatformSDK(
      {
        apiUrl: "http://localhost:8000",
        wsUrl: "ws://localhost:8000",
      },
      token
    );
  },

  /**
   * Create SDK with custom configuration
   */
  create: createSDK,
};
