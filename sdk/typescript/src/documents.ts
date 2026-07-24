/**
 * Documents Client
 *
 * Provides methods for:
 * - Document upload and management
 * - RAG document retrieval
 */

import { HttpClient } from "./client";
import { Document, DocumentUploadResponse } from "./types";

/**
 * Documents API client
 */
export class DocumentsClient {
  private http: HttpClient;

  constructor(http: HttpClient) {
    this.http = http;
  }

  /**
   * List documents
   */
  async list(options?: {
    agentId?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ documents: Document[]; total: number }> {
    const params: Record<string, string | number | undefined> = {};
    if (options?.agentId) params.agent_id = options.agentId;
    if (options?.limit) params.limit = options.limit;
    if (options?.offset) params.offset = options.offset;

    const documents = await this.http.get<Document[]>(
      "/api/documents",
      params
    );

    return {
      documents,
      total: documents.length,
    };
  }

  /**
   * Get document by ID
   */
  async get(documentId: string): Promise<Document> {
    return this.http.get<Document>(`/api/documents/${documentId}`);
  }

  /**
   * Upload a document
   *
   * @example
   * ```typescript
   * // Browser
   * const file = inputElement.files[0];
   * const doc = await sdk.documents.upload(file, agentId);
   *
   * // Node.js
   * const file = new Blob([fs.readFileSync("doc.pdf")], { type: "application/pdf" });
   * const doc = await sdk.documents.upload(file, agentId, "doc.pdf");
   * ```
   */
  async upload(
    file: File | Blob,
    agentId: string,
    filename?: string
  ): Promise<DocumentUploadResponse> {
    return this.http.upload<DocumentUploadResponse>(
      "/api/documents/upload",
      file,
      filename,
      { agent_id: agentId }
    );
  }

  /**
   * Upload multiple documents
   */
  async uploadMany(
    files: Array<{ file: File | Blob; filename?: string }>,
    agentId: string
  ): Promise<DocumentUploadResponse[]> {
    const results: DocumentUploadResponse[] = [];

    for (const { file, filename } of files) {
      const result = await this.upload(file, agentId, filename);
      results.push(result);
    }

    return results;
  }

  /**
   * Delete a document
   */
  async delete(documentId: string): Promise<void> {
    await this.http.delete(`/api/documents/${documentId}`);
  }

  /**
   * Delete multiple documents
   */
  async deleteMany(documentIds: string[]): Promise<void> {
    await Promise.all(documentIds.map((id) => this.delete(id)));
  }

  /**
   * Query documents (RAG search)
   */
  async query(
    agentId: string,
    query: string,
    options?: {
      topK?: number;
      scoreThreshold?: number;
      documentIds?: string[];
    }
  ): Promise<{
    results: Array<{
      documentId: string;
      chunkText: string;
      score: number;
      metadata?: Record<string, unknown>;
    }>;
  }> {
    return this.http.post<{
      results: Array<{
        documentId: string;
        chunkText: string;
        score: number;
        metadata?: Record<string, unknown>;
      }>;
    }>(`/api/documents/query`, {
      agent_id: agentId,
      query,
      top_k: options?.topK,
      score_threshold: options?.scoreThreshold,
      document_ids: options?.documentIds,
    });
  }

  /**
   * Get document content (if stored)
   */
  async getContent(documentId: string): Promise<{
    content: string;
    mimeType: string;
  }> {
    return this.http.get<{
      content: string;
      mimeType: string;
    }>(`/api/documents/${documentId}/content`);
  }

  /**
   * Re-process a document (regenerate embeddings)
   */
  async reprocess(documentId: string): Promise<{
    success: boolean;
    chunksCreated: number;
  }> {
    return this.http.post<{
      success: boolean;
      chunksCreated: number;
    }>(`/api/documents/${documentId}/reprocess`);
  }
}
