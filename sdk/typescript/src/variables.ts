/**
 * Variables Client
 *
 * Provides methods for managing variables at different scopes:
 * - User variables
 * - Agent variables
 * - Organization variables
 */

import { HttpClient } from "./client";
import { Variable, VariableScope } from "./types";

/**
 * Variables API client
 */
export class VariablesClient {
  private http: HttpClient;

  constructor(http: HttpClient) {
    this.http = http;
  }

  // =========================================================================
  // User Variables
  // =========================================================================

  /**
   * Get current user's variables
   */
  async getMyVariables(): Promise<Record<string, unknown>> {
    const response = await this.http.get<{ variables: Record<string, unknown> }>(
      "/api/variables/user/me"
    );
    return response.variables;
  }

  /**
   * Update current user's variables
   */
  async setMyVariables(
    variables: Record<string, unknown>
  ): Promise<Record<string, unknown>> {
    const response = await this.http.put<{ variables: Record<string, unknown> }>(
      "/api/variables/user/me",
      { variables }
    );
    return response.variables;
  }

  /**
   * Update a single user variable
   */
  async setMyVariable(key: string, value: unknown): Promise<void> {
    const current = await this.getMyVariables();
    await this.setMyVariables({ ...current, [key]: value });
  }

  /**
   * Delete a user variable
   */
  async deleteMyVariable(key: string): Promise<void> {
    const current = await this.getMyVariables();
    delete current[key];
    await this.setMyVariables(current);
  }

  // =========================================================================
  // Agent Variables
  // =========================================================================

  /**
   * Get agent variables
   */
  async getAgentVariables(agentId: string): Promise<Record<string, unknown>> {
    const response = await this.http.get<{ variables: Record<string, unknown> }>(
      `/api/variables/agent/${agentId}`
    );
    return response.variables;
  }

  /**
   * Update agent variables (admin only)
   */
  async setAgentVariables(
    agentId: string,
    variables: Record<string, unknown>
  ): Promise<Record<string, unknown>> {
    const response = await this.http.put<{ variables: Record<string, unknown> }>(
      `/api/variables/agent/${agentId}`,
      { variables }
    );
    return response.variables;
  }

  // =========================================================================
  // Organization Variables
  // =========================================================================

  /**
   * Get organization variables
   */
  async getOrgVariables(): Promise<Record<string, unknown>> {
    const response = await this.http.get<{ variables: Record<string, unknown> }>(
      "/api/variables/organization"
    );
    return response.variables;
  }

  /**
   * Update organization variables (admin only)
   */
  async setOrgVariables(
    variables: Record<string, unknown>
  ): Promise<Record<string, unknown>> {
    const response = await this.http.put<{ variables: Record<string, unknown> }>(
      "/api/variables/organization",
      { variables }
    );
    return response.variables;
  }

  // =========================================================================
  // Variable Context
  // =========================================================================

  /**
   * Build full variable context for an agent
   */
  async buildContext(agentId: string): Promise<{
    system: Record<string, unknown>;
    organization: Record<string, unknown>;
    agent: Record<string, unknown>;
    user: Record<string, unknown>;
  }> {
    const response = await this.http.get<{
      context: {
        system: Record<string, unknown>;
        organization: Record<string, unknown>;
        agent: Record<string, unknown>;
        user: Record<string, unknown>;
      };
    }>(`/api/variables/context/${agentId}`);

    return response.context;
  }

  /**
   * Preview variable interpolation
   */
  async previewInterpolation(
    template: string,
    context?: Record<string, unknown>
  ): Promise<{ result: string; usedVariables: string[] }> {
    return this.http.post<{
      result: string;
      usedVariables: string[];
    }>("/api/variables/preview", {
      template,
      context,
    });
  }

  // =========================================================================
  // Utility Methods
  // =========================================================================

  /**
   * Parse variable references from a template
   */
  parseVariables(template: string): Array<{
    match: string;
    scope: string;
    key: string;
    filter?: string;
  }> {
    const regex = /\{\{(\w+)\.(\w+)(?:\s*\|\s*(\w+(?::[^}]+)?))?\}\}/g;
    const variables: Array<{
      match: string;
      scope: string;
      key: string;
      filter?: string;
    }> = [];

    let match;
    while ((match = regex.exec(template)) !== null) {
      variables.push({
        match: match[0],
        scope: match[1],
        key: match[2],
        filter: match[3],
      });
    }

    return variables;
  }

  /**
   * Interpolate variables in a template (client-side)
   */
  interpolate(
    template: string,
    context: Record<string, Record<string, unknown>>
  ): string {
    return template.replace(
      /\{\{(\w+)\.(\w+)(?:\s*\|\s*default:['"]?([^'"}\s]+)['"]?)?\}\}/g,
      (match, scope, key, defaultValue) => {
        const value = context[scope]?.[key];
        if (value !== undefined && value !== null) {
          return String(value);
        }
        return defaultValue !== undefined ? defaultValue : match;
      }
    );
  }
}
