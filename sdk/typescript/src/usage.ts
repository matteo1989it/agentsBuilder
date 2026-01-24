/**
 * Usage Client
 *
 * Provides methods for:
 * - Usage summaries and breakdowns
 * - Cost tracking
 * - Budget management
 */

import { HttpClient } from "./client";
import {
  UsageSummary,
  UserUsageSummary,
  AgentUsageSummary,
  DailyUsage,
  BudgetConfig,
  BudgetStatus,
  CostSummary,
} from "./types";

/**
 * Usage and cost tracking API client
 */
export class UsageClient {
  private http: HttpClient;

  constructor(http: HttpClient) {
    this.http = http;
  }

  // =========================================================================
  // Usage Summaries
  // =========================================================================

  /**
   * Get usage summary
   */
  async getSummary(options?: { days?: number }): Promise<UsageSummary> {
    const params: Record<string, number | undefined> = {};
    if (options?.days) params.days = options.days;

    return this.http.get<UsageSummary>("/api/usage/summary", params);
  }

  /**
   * Get usage breakdown by user
   */
  async getByUser(options?: {
    days?: number;
    limit?: number;
  }): Promise<UserUsageSummary[]> {
    const params: Record<string, number | undefined> = {};
    if (options?.days) params.days = options.days;
    if (options?.limit) params.limit = options.limit;

    return this.http.get<UserUsageSummary[]>("/api/usage/by-user", params);
  }

  /**
   * Get usage breakdown by agent
   */
  async getByAgent(options?: {
    days?: number;
    limit?: number;
  }): Promise<AgentUsageSummary[]> {
    const params: Record<string, number | undefined> = {};
    if (options?.days) params.days = options.days;
    if (options?.limit) params.limit = options.limit;

    return this.http.get<AgentUsageSummary[]>("/api/usage/by-agent", params);
  }

  /**
   * Get daily usage for charts
   */
  async getDaily(options?: { days?: number }): Promise<DailyUsage[]> {
    const params: Record<string, number | undefined> = {};
    if (options?.days) params.days = options.days;

    return this.http.get<DailyUsage[]>("/api/usage/daily", params);
  }

  /**
   * Get current month usage
   */
  async getCurrentMonth(): Promise<CostSummary> {
    return this.http.get<CostSummary>("/api/usage/current-month");
  }

  /**
   * Get today's usage
   */
  async getToday(): Promise<CostSummary> {
    return this.http.get<CostSummary>("/api/usage/today");
  }

  /**
   * Get my personal usage
   */
  async getMyUsage(options?: { days?: number }): Promise<CostSummary> {
    const params: Record<string, number | undefined> = {};
    if (options?.days) params.days = options.days;

    return this.http.get<CostSummary>("/api/usage/my-usage", params);
  }

  // =========================================================================
  // Budget Management
  // =========================================================================

  /**
   * Get current budget status
   */
  async getBudgetStatus(): Promise<BudgetStatus> {
    return this.http.get<BudgetStatus>("/api/usage/budget");
  }

  /**
   * Get budget configuration (admin only)
   */
  async getBudgetConfig(): Promise<BudgetConfig | null> {
    try {
      return await this.http.get<BudgetConfig>("/api/usage/budget/config");
    } catch {
      return null;
    }
  }

  /**
   * Set budget configuration (admin only)
   */
  async setBudgetConfig(config: {
    monthlyLimitUsd?: number;
    dailyLimitUsd?: number;
    alertThresholdPercent?: number;
  }): Promise<BudgetConfig> {
    return this.http.put<BudgetConfig>("/api/usage/budget/config", {
      monthly_limit_usd: config.monthlyLimitUsd,
      daily_limit_usd: config.dailyLimitUsd,
      alert_threshold_percent: config.alertThresholdPercent,
    });
  }

  // =========================================================================
  // Utility Methods
  // =========================================================================

  /**
   * Get cost estimate for a request
   *
   * Note: This is a client-side estimate based on token counts.
   * Actual costs may vary.
   */
  estimateCost(
    model: string,
    promptTokens: number,
    completionTokens: number
  ): number {
    // Approximate pricing per 1K tokens (as of 2024)
    const pricing: Record<string, { input: number; output: number }> = {
      "gpt-4-turbo": { input: 0.01, output: 0.03 },
      "gpt-4": { input: 0.03, output: 0.06 },
      "gpt-3.5-turbo": { input: 0.0005, output: 0.0015 },
      "claude-3-opus": { input: 0.015, output: 0.075 },
      "claude-3-sonnet": { input: 0.003, output: 0.015 },
      "claude-3-haiku": { input: 0.00025, output: 0.00125 },
    };

    // Find matching pricing
    let modelPricing = { input: 0.01, output: 0.03 }; // Default to GPT-4 pricing
    for (const [key, value] of Object.entries(pricing)) {
      if (model.toLowerCase().includes(key.replace("-", ""))) {
        modelPricing = value;
        break;
      }
    }

    const inputCost = (promptTokens / 1000) * modelPricing.input;
    const outputCost = (completionTokens / 1000) * modelPricing.output;

    return Math.round((inputCost + outputCost) * 1000000) / 1000000;
  }

  /**
   * Format cost as currency string
   */
  formatCost(costUsd: number, currency = "USD"): string {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency,
      minimumFractionDigits: 2,
      maximumFractionDigits: 6,
    }).format(costUsd);
  }
}
