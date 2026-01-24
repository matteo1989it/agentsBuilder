/**
 * Workflows Client
 *
 * Provides methods for:
 * - Workflow management
 * - Workflow execution
 * - Execution status and history
 */

import { HttpClient } from "./client";
import {
  Workflow,
  WorkflowExecution,
  WorkflowTriggerRequest,
} from "./types";

/**
 * Workflows API client
 */
export class WorkflowsClient {
  private http: HttpClient;

  constructor(http: HttpClient) {
    this.http = http;
  }

  // =========================================================================
  // Workflow Management
  // =========================================================================

  /**
   * List workflows
   */
  async list(options?: {
    enabled?: boolean;
    limit?: number;
    offset?: number;
  }): Promise<{ workflows: Workflow[]; total: number }> {
    const params: Record<string, string | number | boolean | undefined> = {};
    if (options?.enabled !== undefined) params.enabled = options.enabled;
    if (options?.limit) params.limit = options.limit;
    if (options?.offset) params.offset = options.offset;

    const workflows = await this.http.get<Workflow[]>(
      "/api/workflows",
      params
    );

    return {
      workflows,
      total: workflows.length,
    };
  }

  /**
   * Get workflow by ID
   */
  async get(workflowId: string): Promise<Workflow> {
    return this.http.get<Workflow>(`/api/workflows/${workflowId}`);
  }

  /**
   * Create a workflow
   */
  async create(
    input: Omit<Workflow, "id" | "orgId" | "createdAt" | "updatedAt">
  ): Promise<Workflow> {
    return this.http.post<Workflow>("/api/workflows", input);
  }

  /**
   * Update a workflow
   */
  async update(
    workflowId: string,
    input: Partial<Omit<Workflow, "id" | "orgId" | "createdAt" | "updatedAt">>
  ): Promise<Workflow> {
    return this.http.put<Workflow>(`/api/workflows/${workflowId}`, input);
  }

  /**
   * Delete a workflow
   */
  async delete(workflowId: string): Promise<void> {
    await this.http.delete(`/api/workflows/${workflowId}`);
  }

  /**
   * Enable a workflow
   */
  async enable(workflowId: string): Promise<Workflow> {
    return this.http.patch<Workflow>(`/api/workflows/${workflowId}`, {
      enabled: true,
    });
  }

  /**
   * Disable a workflow
   */
  async disable(workflowId: string): Promise<Workflow> {
    return this.http.patch<Workflow>(`/api/workflows/${workflowId}`, {
      enabled: false,
    });
  }

  // =========================================================================
  // Workflow Execution
  // =========================================================================

  /**
   * Trigger workflow execution
   */
  async trigger(
    workflowId: string,
    request?: WorkflowTriggerRequest
  ): Promise<WorkflowExecution> {
    return this.http.post<WorkflowExecution>(
      `/api/workflows/${workflowId}/execute`,
      request || {}
    );
  }

  /**
   * Get execution status
   */
  async getExecution(executionId: string): Promise<WorkflowExecution> {
    return this.http.get<WorkflowExecution>(
      `/api/workflows/executions/${executionId}`
    );
  }

  /**
   * List executions for a workflow
   */
  async listExecutions(
    workflowId: string,
    options?: {
      status?: "pending" | "running" | "completed" | "failed";
      limit?: number;
      offset?: number;
    }
  ): Promise<{ executions: WorkflowExecution[]; total: number }> {
    const params: Record<string, string | number | undefined> = {};
    if (options?.status) params.status = options.status;
    if (options?.limit) params.limit = options.limit;
    if (options?.offset) params.offset = options.offset;

    const executions = await this.http.get<WorkflowExecution[]>(
      `/api/workflows/${workflowId}/executions`,
      params
    );

    return {
      executions,
      total: executions.length,
    };
  }

  /**
   * Cancel a running execution
   */
  async cancelExecution(executionId: string): Promise<WorkflowExecution> {
    return this.http.post<WorkflowExecution>(
      `/api/workflows/executions/${executionId}/cancel`
    );
  }

  /**
   * Retry a failed execution
   */
  async retryExecution(executionId: string): Promise<WorkflowExecution> {
    return this.http.post<WorkflowExecution>(
      `/api/workflows/executions/${executionId}/retry`
    );
  }

  /**
   * Wait for execution to complete
   */
  async waitForCompletion(
    executionId: string,
    options?: {
      pollInterval?: number;
      timeout?: number;
    }
  ): Promise<WorkflowExecution> {
    const pollInterval = options?.pollInterval || 1000;
    const timeout = options?.timeout || 300000; // 5 minutes
    const startTime = Date.now();

    while (Date.now() - startTime < timeout) {
      const execution = await this.getExecution(executionId);

      if (
        execution.status === "completed" ||
        execution.status === "failed"
      ) {
        return execution;
      }

      await new Promise((resolve) => setTimeout(resolve, pollInterval));
    }

    throw new Error(`Execution ${executionId} timed out`);
  }
}
