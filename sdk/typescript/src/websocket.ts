/**
 * WebSocket Client for Real-time Chat
 *
 * Provides WebSocket functionality for:
 * - Streaming chat responses
 * - Real-time tool execution visibility
 * - Connection management with auto-reconnect
 */

import { ChatEvent, ChatStreamOptions, SDKError } from "./types";

/**
 * WebSocket connection state
 */
export type ConnectionState =
  | "disconnected"
  | "connecting"
  | "connected"
  | "reconnecting";

/**
 * WebSocket client options
 */
export interface WebSocketOptions {
  /** Maximum reconnect attempts (default: 5) */
  maxReconnectAttempts?: number;
  /** Reconnect delay in ms (default: 1000) */
  reconnectDelay?: number;
  /** Reconnect delay multiplier (default: 1.5) */
  reconnectDelayMultiplier?: number;
  /** Maximum reconnect delay in ms (default: 30000) */
  maxReconnectDelay?: number;
  /** Heartbeat interval in ms (default: 30000) */
  heartbeatInterval?: number;
  /** Connection timeout in ms (default: 10000) */
  connectionTimeout?: number;
}

/**
 * Message listener callback
 */
export type MessageListener = (event: ChatEvent) => void;

/**
 * State change listener callback
 */
export type StateListener = (state: ConnectionState) => void;

/**
 * WebSocket client for streaming chat
 */
export class WebSocketClient {
  private wsUrl: string;
  private token: string;
  private options: Required<WebSocketOptions>;
  private ws: WebSocket | null = null;
  private state: ConnectionState = "disconnected";
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null;
  private messageListeners: Set<MessageListener> = new Set();
  private stateListeners: Set<StateListener> = new Set();
  private pendingMessages: string[] = [];
  private currentAgentId: string | null = null;

  constructor(
    wsUrl: string,
    token: string,
    options: WebSocketOptions = {}
  ) {
    this.wsUrl = wsUrl.replace(/\/$/, "");
    this.token = token;
    this.options = {
      maxReconnectAttempts: options.maxReconnectAttempts ?? 5,
      reconnectDelay: options.reconnectDelay ?? 1000,
      reconnectDelayMultiplier: options.reconnectDelayMultiplier ?? 1.5,
      maxReconnectDelay: options.maxReconnectDelay ?? 30000,
      heartbeatInterval: options.heartbeatInterval ?? 30000,
      connectionTimeout: options.connectionTimeout ?? 10000,
    };
  }

  /**
   * Get current connection state
   */
  getState(): ConnectionState {
    return this.state;
  }

  /**
   * Check if connected
   */
  isConnected(): boolean {
    return this.state === "connected" && this.ws?.readyState === WebSocket.OPEN;
  }

  /**
   * Update token (for token refresh)
   */
  updateToken(token: string): void {
    this.token = token;
    // If connected, reconnect with new token
    if (this.isConnected() && this.currentAgentId) {
      this.reconnect();
    }
  }

  /**
   * Connect to an agent's chat endpoint
   */
  async connect(agentId: string): Promise<void> {
    if (this.isConnected() && this.currentAgentId === agentId) {
      return;
    }

    // Disconnect existing connection
    if (this.ws) {
      this.disconnect();
    }

    this.currentAgentId = agentId;
    this.setState("connecting");

    return new Promise((resolve, reject) => {
      const url = `${this.wsUrl}/ws/chat/${agentId}?token=${encodeURIComponent(this.token)}`;

      // Connection timeout
      const timeoutId = setTimeout(() => {
        if (this.state === "connecting") {
          this.ws?.close();
          reject(new SDKError("Connection timeout", 408, "WS_TIMEOUT"));
        }
      }, this.options.connectionTimeout);

      try {
        this.ws = new WebSocket(url);

        this.ws.onopen = () => {
          clearTimeout(timeoutId);
          this.setState("connected");
          this.reconnectAttempts = 0;
          this.startHeartbeat();
          this.flushPendingMessages();
          resolve();
        };

        this.ws.onmessage = (event) => {
          this.handleMessage(event.data);
        };

        this.ws.onerror = (error) => {
          console.error("[WebSocket] Error:", error);
        };

        this.ws.onclose = (event) => {
          clearTimeout(timeoutId);
          this.stopHeartbeat();

          if (this.state === "connecting") {
            reject(
              new SDKError(
                `Connection failed: ${event.reason || "Unknown"}`,
                event.code,
                "WS_CONNECTION_FAILED"
              )
            );
          } else if (event.code !== 1000) {
            // Abnormal close - attempt reconnect
            this.handleDisconnect();
          } else {
            this.setState("disconnected");
          }
        };
      } catch (error) {
        clearTimeout(timeoutId);
        reject(
          new SDKError(
            error instanceof Error ? error.message : "WebSocket error",
            0,
            "WS_ERROR"
          )
        );
      }
    });
  }

  /**
   * Disconnect from WebSocket
   */
  disconnect(): void {
    this.stopReconnect();
    this.stopHeartbeat();

    if (this.ws) {
      this.ws.onclose = null; // Prevent reconnect
      this.ws.close(1000, "Client disconnect");
      this.ws = null;
    }

    this.currentAgentId = null;
    this.setState("disconnected");
  }

  /**
   * Send a chat message
   */
  send(message: string, conversationId?: string | null): void {
    const payload = JSON.stringify({
      message,
      conversation_id: conversationId || null,
    });

    if (this.isConnected()) {
      this.ws!.send(payload);
    } else {
      // Queue message for when connected
      this.pendingMessages.push(payload);
    }
  }

  /**
   * Send message and receive streaming response
   */
  async chat(
    message: string,
    options: ChatStreamOptions & { conversationId?: string | null } = {}
  ): Promise<string> {
    return new Promise((resolve, reject) => {
      if (!this.isConnected()) {
        reject(new SDKError("Not connected", 0, "WS_NOT_CONNECTED"));
        return;
      }

      let fullResponse = "";
      let currentConversationId: string | null = null;

      const listener: MessageListener = (event: ChatEvent) => {
        switch (event.type) {
          case "conversation_started":
            currentConversationId = event.conversationId || null;
            options.onStart?.(currentConversationId!);
            break;

          case "chunk":
            if (event.content) {
              fullResponse += event.content;
              options.onChunk?.(event.content);
            }
            break;

          case "tool_call_start":
            if (event.toolName) {
              options.onToolCallStart?.(
                event.toolName,
                event.toolArguments || {},
                event.toolCallId
              );
            }
            break;

          case "tool_call_end":
            if (event.toolName) {
              options.onToolCallEnd?.(
                event.toolName,
                event.toolResult,
                event.toolCallId
              );
            }
            break;

          case "thinking":
            options.onThinking?.(event.content);
            break;

          case "complete":
            this.removeMessageListener(listener);
            options.onComplete?.(event.conversationId || currentConversationId!);
            resolve(fullResponse);
            break;

          case "error":
            this.removeMessageListener(listener);
            const error = new SDKError(
              event.error || "Chat error",
              0,
              "CHAT_ERROR"
            );
            options.onError?.(error);
            reject(error);
            break;
        }
      };

      this.addMessageListener(listener);
      this.send(message, options.conversationId);
    });
  }

  /**
   * Add message listener
   */
  addMessageListener(listener: MessageListener): void {
    this.messageListeners.add(listener);
  }

  /**
   * Remove message listener
   */
  removeMessageListener(listener: MessageListener): void {
    this.messageListeners.delete(listener);
  }

  /**
   * Add state change listener
   */
  addStateListener(listener: StateListener): void {
    this.stateListeners.add(listener);
  }

  /**
   * Remove state change listener
   */
  removeStateListener(listener: StateListener): void {
    this.stateListeners.delete(listener);
  }

  /**
   * Handle incoming message
   */
  private handleMessage(data: string): void {
    try {
      const event = JSON.parse(data) as ChatEvent;
      this.messageListeners.forEach((listener) => listener(event));
    } catch (error) {
      console.error("[WebSocket] Failed to parse message:", error);
    }
  }

  /**
   * Update connection state
   */
  private setState(state: ConnectionState): void {
    if (this.state !== state) {
      this.state = state;
      this.stateListeners.forEach((listener) => listener(state));
    }
  }

  /**
   * Handle unexpected disconnect
   */
  private handleDisconnect(): void {
    if (this.reconnectAttempts >= this.options.maxReconnectAttempts) {
      this.setState("disconnected");
      console.error("[WebSocket] Max reconnect attempts reached");
      return;
    }

    this.setState("reconnecting");
    this.reconnect();
  }

  /**
   * Attempt to reconnect
   */
  private reconnect(): void {
    this.stopReconnect();

    const delay = Math.min(
      this.options.reconnectDelay *
        Math.pow(this.options.reconnectDelayMultiplier, this.reconnectAttempts),
      this.options.maxReconnectDelay
    );

    this.reconnectAttempts++;

    console.log(
      `[WebSocket] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`
    );

    this.reconnectTimer = setTimeout(async () => {
      if (this.currentAgentId) {
        try {
          await this.connect(this.currentAgentId);
        } catch {
          // Will trigger another reconnect attempt
        }
      }
    }, delay);
  }

  /**
   * Stop reconnect timer
   */
  private stopReconnect(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }

  /**
   * Start heartbeat
   */
  private startHeartbeat(): void {
    this.stopHeartbeat();

    this.heartbeatTimer = setInterval(() => {
      if (this.isConnected()) {
        this.ws!.send(JSON.stringify({ type: "ping" }));
      }
    }, this.options.heartbeatInterval);
  }

  /**
   * Stop heartbeat
   */
  private stopHeartbeat(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
  }

  /**
   * Flush pending messages
   */
  private flushPendingMessages(): void {
    while (this.pendingMessages.length > 0 && this.isConnected()) {
      const message = this.pendingMessages.shift();
      if (message) {
        this.ws!.send(message);
      }
    }
  }
}

/**
 * Create async iterator for streaming chat
 */
export function createChatStream(
  ws: WebSocketClient,
  message: string,
  conversationId?: string | null
): AsyncIterable<ChatEvent> {
  return {
    [Symbol.asyncIterator](): AsyncIterator<ChatEvent> {
      const events: ChatEvent[] = [];
      let resolveNext: ((value: IteratorResult<ChatEvent>) => void) | null = null;
      let done = false;
      let error: Error | null = null;

      const listener: MessageListener = (event: ChatEvent) => {
        if (event.type === "complete" || event.type === "error") {
          done = true;
          if (event.type === "error") {
            error = new SDKError(event.error || "Chat error", 0, "CHAT_ERROR");
          }
        }

        if (resolveNext) {
          const resolve = resolveNext;
          resolveNext = null;
          resolve({ value: event, done: false });
        } else {
          events.push(event);
        }
      };

      ws.addMessageListener(listener);
      ws.send(message, conversationId);

      return {
        async next(): Promise<IteratorResult<ChatEvent>> {
          if (error) {
            ws.removeMessageListener(listener);
            throw error;
          }

          if (events.length > 0) {
            const event = events.shift()!;
            if (event.type === "complete" || event.type === "error") {
              ws.removeMessageListener(listener);
            }
            return { value: event, done: false };
          }

          if (done) {
            ws.removeMessageListener(listener);
            return { value: undefined as unknown as ChatEvent, done: true };
          }

          return new Promise((resolve) => {
            resolveNext = resolve;
          });
        },

        async return(): Promise<IteratorResult<ChatEvent>> {
          ws.removeMessageListener(listener);
          return { value: undefined as unknown as ChatEvent, done: true };
        },
      };
    },
  };
}
