/**
 * LLM Client
 *
 * Provides direct access to LLM providers:
 * - List providers and models
 * - Direct completions
 * - Model information
 */

import { HttpClient } from "./client";
import {
  ProviderInfo,
  ModelInfo,
  CompletionRequest,
  CompletionResponse,
} from "./types";

/**
 * LLM API client for direct model access
 */
export class LLMClient {
  private http: HttpClient;

  constructor(http: HttpClient) {
    this.http = http;
  }

  /**
   * List available providers
   */
  async listProviders(): Promise<{
    providers: ProviderInfo[];
    configured: string[];
    total: number;
  }> {
    return this.http.get<{
      providers: ProviderInfo[];
      configured: string[];
      total: number;
    }>("/api/llm/providers");
  }

  /**
   * List models for a provider
   */
  async listModels(provider: string): Promise<{
    provider: string;
    models: string[];
    common: string[];
    total: number;
  }> {
    return this.http.get<{
      provider: string;
      models: string[];
      common: string[];
      total: number;
    }>(`/api/llm/models/${provider}`);
  }

  /**
   * Get model information
   */
  async getModelInfo(provider: string, model: string): Promise<ModelInfo> {
    return this.http.get<ModelInfo>("/api/llm/model/info", {
      provider,
      model,
    });
  }

  /**
   * Create a completion
   *
   * This is for direct LLM access without agents.
   * For agent-based interactions, use AgentClient.
   *
   * @example
   * ```typescript
   * const response = await sdk.llm.complete({
   *   provider: "openai",
   *   model: "gpt-4-turbo",
   *   messages: [
   *     { role: "user", content: "Hello!" }
   *   ],
   *   temperature: 0.7,
   * });
   * console.log(response.choices[0].message.content);
   * ```
   */
  async complete(request: CompletionRequest): Promise<CompletionResponse> {
    const response = await this.http.post<{
      id: string;
      model: string;
      choices: Array<{
        index: number;
        message: {
          role: string;
          content: string;
          tool_calls?: Array<{
            id: string;
            type: string;
            function: {
              name: string;
              arguments: string;
            };
          }>;
        };
        finish_reason: string;
      }>;
      usage?: {
        prompt_tokens: number;
        completion_tokens: number;
        total_tokens: number;
      };
    }>("/api/llm/completion", {
      provider: request.provider,
      model: request.model,
      messages: request.messages,
      temperature: request.temperature,
      max_tokens: request.maxTokens,
      tools: request.tools,
      stream: request.stream,
    });

    // Transform response to camelCase
    return {
      id: response.id,
      model: response.model,
      choices: response.choices.map((c) => ({
        index: c.index,
        message: {
          role: c.message.role,
          content: c.message.content,
          toolCalls: c.message.tool_calls?.map((tc) => ({
            id: tc.id,
            type: tc.type,
            function: {
              name: tc.function.name,
              arguments: tc.function.arguments,
            },
          })),
        },
        finishReason: c.finish_reason,
      })),
      usage: response.usage
        ? {
            promptTokens: response.usage.prompt_tokens,
            completionTokens: response.usage.completion_tokens,
            totalTokens: response.usage.total_tokens,
          }
        : undefined,
    };
  }

  /**
   * Check LLM health
   */
  async health(): Promise<{
    status: string;
    litellmVersion: string;
    useLitellm: boolean;
    configuredProviders: string[];
    routerConfigured: boolean;
  }> {
    const response = await this.http.get<{
      status: string;
      litellm_version: string;
      use_litellm: boolean;
      configured_providers: string[];
      router_configured: boolean;
    }>("/api/llm/health");

    return {
      status: response.status,
      litellmVersion: response.litellm_version,
      useLitellm: response.use_litellm,
      configuredProviders: response.configured_providers,
      routerConfigured: response.router_configured,
    };
  }

  /**
   * Get router status
   */
  async getRouterStatus(): Promise<{
    configured: boolean;
    modelList?: number;
    routingStrategy?: string;
    numRetries?: number;
    message?: string;
  }> {
    const response = await this.http.get<{
      configured: boolean;
      model_list?: number;
      routing_strategy?: string;
      num_retries?: number;
      message?: string;
    }>("/api/llm/router/status");

    return {
      configured: response.configured,
      modelList: response.model_list,
      routingStrategy: response.routing_strategy,
      numRetries: response.num_retries,
      message: response.message,
    };
  }
}
