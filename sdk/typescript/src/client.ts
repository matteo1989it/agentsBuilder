/**
 * HTTP Client for AI Agent Platform API
 *
 * Provides base HTTP functionality with:
 * - Automatic token handling and refresh
 * - Request/response interceptors
 * - Error handling
 * - Timeout management
 */

import { SDKConfig, SDKError, APIError } from "./types";

/**
 * HTTP request options
 */
export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  headers?: Record<string, string>;
  body?: unknown;
  timeout?: number;
  signal?: AbortSignal;
}

/**
 * Base HTTP client for API communication
 */
export class HttpClient {
  private config: SDKConfig;
  private token: string | null = null;

  constructor(config: SDKConfig) {
    this.config = {
      timeout: 30000,
      debug: false,
      ...config,
    };
    this.token = config.token || null;
  }

  /**
   * Set authentication token
   */
  setToken(token: string): void {
    this.token = token;
  }

  /**
   * Get current token
   */
  getToken(): string | null {
    return this.token;
  }

  /**
   * Clear authentication token
   */
  clearToken(): void {
    this.token = null;
  }

  /**
   * Get full URL for an endpoint
   */
  private getUrl(endpoint: string): string {
    const baseUrl = this.config.apiUrl.replace(/\/$/, "");
    const path = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
    return `${baseUrl}${path}`;
  }

  /**
   * Build request headers
   */
  private buildHeaders(customHeaders?: Record<string, string>): Headers {
    const headers = new Headers({
      "Content-Type": "application/json",
      Accept: "application/json",
      ...customHeaders,
    });

    if (this.token) {
      headers.set("Authorization", `Bearer ${this.token}`);
    }

    return headers;
  }

  /**
   * Log debug message
   */
  private log(message: string, data?: unknown): void {
    if (this.config.debug) {
      console.log(`[SDK] ${message}`, data ?? "");
    }
  }

  /**
   * Handle API error response
   */
  private async handleErrorResponse(response: Response): Promise<never> {
    let errorData: APIError;

    try {
      const json = await response.json();
      errorData = {
        status: response.status,
        message: json.detail || json.message || response.statusText,
        detail: json.detail,
        code: json.code,
      };
    } catch {
      errorData = {
        status: response.status,
        message: response.statusText || "Unknown error",
      };
    }

    this.log("API Error", errorData);

    // Handle token expiration
    if (response.status === 401 && this.config.onTokenExpired) {
      this.log("Token expired, attempting refresh");
      try {
        const newToken = await this.config.onTokenExpired();
        this.setToken(newToken);
        // Caller should retry the request
        throw new SDKError(
          "Token refreshed, retry request",
          401,
          "TOKEN_REFRESHED"
        );
      } catch (refreshError) {
        if (refreshError instanceof SDKError) {
          throw refreshError;
        }
        throw new SDKError("Token refresh failed", 401, "TOKEN_REFRESH_FAILED");
      }
    }

    throw SDKError.fromAPIError(errorData);
  }

  /**
   * Make HTTP request
   */
  async request<T>(endpoint: string, options: RequestOptions = {}): Promise<T> {
    const { method = "GET", headers, body, timeout, signal } = options;

    const url = this.getUrl(endpoint);
    const requestHeaders = this.buildHeaders(headers);

    // Create abort controller for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(
      () => controller.abort(),
      timeout || this.config.timeout
    );

    // Combine signals if provided
    const combinedSignal = signal
      ? this.combineSignals(signal, controller.signal)
      : controller.signal;

    this.log(`${method} ${url}`, body);

    try {
      const response = await fetch(url, {
        method,
        headers: requestHeaders,
        body: body ? JSON.stringify(body) : undefined,
        signal: combinedSignal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        await this.handleErrorResponse(response);
      }

      // Handle empty response
      const contentType = response.headers.get("content-type");
      if (!contentType || !contentType.includes("application/json")) {
        return {} as T;
      }

      const data = await response.json();
      this.log(`Response ${response.status}`, data);

      return data as T;
    } catch (error) {
      clearTimeout(timeoutId);

      if (error instanceof SDKError) {
        throw error;
      }

      if (error instanceof Error) {
        if (error.name === "AbortError") {
          throw new SDKError("Request timeout", 408, "TIMEOUT");
        }
        throw new SDKError(error.message, 0, "NETWORK_ERROR");
      }

      throw new SDKError("Unknown error", 0, "UNKNOWN");
    }
  }

  /**
   * Combine multiple abort signals
   */
  private combineSignals(
    signal1: AbortSignal,
    signal2: AbortSignal
  ): AbortSignal {
    const controller = new AbortController();

    const abort = () => controller.abort();

    signal1.addEventListener("abort", abort);
    signal2.addEventListener("abort", abort);

    return controller.signal;
  }

  /**
   * GET request
   */
  async get<T>(
    endpoint: string,
    params?: Record<string, string | number | boolean | undefined>
  ): Promise<T> {
    let url = endpoint;
    if (params) {
      const searchParams = new URLSearchParams();
      for (const [key, value] of Object.entries(params)) {
        if (value !== undefined) {
          searchParams.append(key, String(value));
        }
      }
      const queryString = searchParams.toString();
      if (queryString) {
        url += `?${queryString}`;
      }
    }
    return this.request<T>(url, { method: "GET" });
  }

  /**
   * POST request
   */
  async post<T>(endpoint: string, body?: unknown): Promise<T> {
    return this.request<T>(endpoint, { method: "POST", body });
  }

  /**
   * PUT request
   */
  async put<T>(endpoint: string, body?: unknown): Promise<T> {
    return this.request<T>(endpoint, { method: "PUT", body });
  }

  /**
   * PATCH request
   */
  async patch<T>(endpoint: string, body?: unknown): Promise<T> {
    return this.request<T>(endpoint, { method: "PATCH", body });
  }

  /**
   * DELETE request
   */
  async delete<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: "DELETE" });
  }

  /**
   * Upload file
   */
  async upload<T>(
    endpoint: string,
    file: File | Blob,
    filename?: string,
    additionalFields?: Record<string, string>
  ): Promise<T> {
    const url = this.getUrl(endpoint);
    const formData = new FormData();

    formData.append("file", file, filename || "file");

    if (additionalFields) {
      for (const [key, value] of Object.entries(additionalFields)) {
        formData.append(key, value);
      }
    }

    const headers = new Headers();
    if (this.token) {
      headers.set("Authorization", `Bearer ${this.token}`);
    }
    // Don't set Content-Type - let browser set it with boundary

    const response = await fetch(url, {
      method: "POST",
      headers,
      body: formData,
    });

    if (!response.ok) {
      await this.handleErrorResponse(response);
    }

    return response.json();
  }
}
