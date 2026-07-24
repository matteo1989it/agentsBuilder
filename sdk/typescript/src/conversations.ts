/**
 * Conversations Client
 *
 * Provides methods for:
 * - Listing conversations
 * - Getting conversation details and history
 * - Archiving and deleting conversations
 */

import { HttpClient } from "./client";
import {
  Conversation,
  ConversationListResponse,
  Message,
} from "./types";

/**
 * Conversations API client
 */
export class ConversationsClient {
  private http: HttpClient;

  constructor(http: HttpClient) {
    this.http = http;
  }

  /**
   * List conversations
   */
  async list(options?: {
    agentId?: string;
    status?: "active" | "archived";
    limit?: number;
    offset?: number;
  }): Promise<ConversationListResponse> {
    const params: Record<string, string | number | undefined> = {};
    if (options?.agentId) params.agent_id = options.agentId;
    if (options?.status) params.status = options.status;
    if (options?.limit) params.limit = options.limit;
    if (options?.offset) params.offset = options.offset;

    const conversations = await this.http.get<Conversation[]>(
      "/api/conversations",
      params
    );

    return {
      conversations,
      total: conversations.length,
    };
  }

  /**
   * Get conversation by ID
   */
  async get(conversationId: string): Promise<Conversation> {
    return this.http.get<Conversation>(`/api/conversations/${conversationId}`);
  }

  /**
   * Get conversation messages
   */
  async getMessages(
    conversationId: string,
    options?: {
      limit?: number;
      offset?: number;
    }
  ): Promise<Message[]> {
    const conversation = await this.get(conversationId);
    let messages = conversation.messages;

    if (options?.offset) {
      messages = messages.slice(options.offset);
    }
    if (options?.limit) {
      messages = messages.slice(0, options.limit);
    }

    return messages;
  }

  /**
   * Archive a conversation
   */
  async archive(conversationId: string): Promise<Conversation> {
    return this.http.patch<Conversation>(
      `/api/conversations/${conversationId}`,
      { status: "archived" }
    );
  }

  /**
   * Unarchive a conversation
   */
  async unarchive(conversationId: string): Promise<Conversation> {
    return this.http.patch<Conversation>(
      `/api/conversations/${conversationId}`,
      { status: "active" }
    );
  }

  /**
   * Delete a conversation
   */
  async delete(conversationId: string): Promise<void> {
    await this.http.delete(`/api/conversations/${conversationId}`);
  }

  /**
   * Search conversations
   */
  async search(query: string, options?: {
    agentId?: string;
    limit?: number;
  }): Promise<{
    results: Array<{
      conversationId: string;
      agentId: string;
      message: string;
      role: string;
      timestamp: string;
      score: number;
    }>;
    total: number;
  }> {
    const params: Record<string, string | number | undefined> = { q: query };
    if (options?.agentId) params.agent_id = options.agentId;
    if (options?.limit) params.limit = options.limit;

    return this.http.get("/api/search/messages", params);
  }
}
