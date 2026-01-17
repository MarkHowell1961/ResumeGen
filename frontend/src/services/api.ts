const API_BASE_URL = 'http://127.0.0.1:8765/api';
const DEFAULT_TIMEOUT_MS = 60000; // 60 seconds for LLM operations

import type { JobDescription } from '../types';

class ApiError extends Error {
  status: number;
  details?: string;

  constructor(status: number, message: string, details?: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.details = details;
  }

  static fromStatus(status: number, rawMessage: string): ApiError {
    // Map HTTP status codes to user-friendly messages
    const messages: Record<number, string> = {
      400: 'Invalid request. Please check your input and try again.',
      401: 'Authentication required. Please check your API credentials.',
      403: 'Access denied. You do not have permission for this action.',
      404: 'The requested resource was not found.',
      408: 'Request timed out. The server took too long to respond.',
      422: 'Invalid data provided. Please check your input.',
      429: 'Too many requests. Please wait a moment and try again.',
      500: 'Server error. Please try again later.',
      502: 'Backend service unavailable. Please ensure the backend is running.',
      503: 'Service temporarily unavailable. Please try again later.',
      504: 'Gateway timeout. The operation took too long.',
    };

    const userMessage = messages[status] || `Request failed (${status})`;

    // Try to extract detail from JSON error response
    let details: string | undefined;
    try {
      const parsed = JSON.parse(rawMessage);
      details = parsed.detail || parsed.message || parsed.error;
    } catch {
      details = rawMessage || undefined;
    }

    return new ApiError(status, userMessage, details);
  }

  get fullMessage(): string {
    return this.details ? `${this.message}: ${this.details}` : this.message;
  }
}

class TimeoutError extends Error {
  constructor(message = 'Request timed out') {
    super(message);
    this.name = 'TimeoutError';
  }
}

/**
 * Fetch with timeout support
 */
async function fetchWithTimeout(
  url: string,
  options: RequestInit = {},
  timeoutMs: number = DEFAULT_TIMEOUT_MS
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
    });
    return response;
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') {
      throw new TimeoutError('Request timed out. Please try again.');
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const errorText = await response.text();
    throw ApiError.fromStatus(response.status, errorText);
  }
  return response.json();
}

export const api = {
  // Health check
  async health(): Promise<{ status: string; timestamp: string; version: string }> {
    const response = await fetch(`${API_BASE_URL.replace('/api', '')}/health`);
    return handleResponse(response);
  },

  // Resumes
  async listResumes() {
    const response = await fetch(`${API_BASE_URL}/resumes`);
    return handleResponse(response);
  },

  async getMasterResume() {
    const response = await fetch(`${API_BASE_URL}/resumes/master`);
    return handleResponse(response);
  },

  async getResume(id: string) {
    const response = await fetch(`${API_BASE_URL}/resumes/${id}`);
    return handleResponse(response);
  },

  async createResume(data: unknown) {
    const response = await fetch(`${API_BASE_URL}/resumes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async updateResume(id: string, data: { is_master?: boolean }) {
    const response = await fetch(`${API_BASE_URL}/resumes/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async deleteResume(id: string) {
    const response = await fetch(`${API_BASE_URL}/resumes/${id}`, {
      method: 'DELETE',
    });
    if (!response.ok) {
      throw new ApiError(response.status, 'Failed to delete resume');
    }
  },

  // Jobs
  async listJobs(limit = 100, offset = 0) {
    const response = await fetch(`${API_BASE_URL}/jobs?limit=${limit}&offset=${offset}`);
    return handleResponse(response);
  },

  async getJob(jobId: string) {
    const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`);
    return handleResponse(response);
  },

  async searchJobs(query: string, limit = 20) {
    const response = await fetch(
      `${API_BASE_URL}/jobs/search?q=${encodeURIComponent(query)}&limit=${limit}`
    );
    return handleResponse(response);
  },

  async getJobStats() {
    const response = await fetch(`${API_BASE_URL}/jobs/stats`);
    return handleResponse(response);
  },

  async parseJobUrl(url: string) {
    const response = await fetch(`${API_BASE_URL}/jobs/parse`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });
    return handleResponse(response);
  },

  async parseJobWithLLM(url: string, provider = 'opencode-zen') {
    const response = await fetchWithTimeout(
      `${API_BASE_URL}/jobs/llm-parse`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url, provider }),
      },
      120000 // 2 minutes for LLM URL analysis
    );
    return handleResponse(response);
  },

  async createManualJob(data: unknown) {
    const response = await fetch(`${API_BASE_URL}/jobs/manual`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async deleteJob(jobId: string) {
    const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`, {
      method: 'DELETE',
    });
    if (!response.ok) {
      throw new ApiError(response.status, 'Failed to delete job');
    }
  },

  async updateJob(jobId: string, data: JobDescription): Promise<JobDescription> {
    const response = await fetch(`${API_BASE_URL}/jobs/${jobId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    return handleResponse(response);
  },

  async getJobKeywords(jobId: string): Promise<string[]> {
    const response = await fetch(`${API_BASE_URL}/jobs/${jobId}/keywords`);
    return handleResponse(response);
  },

  // LLM
  async listProviders() {
    const response = await fetch(`${API_BASE_URL}/llm/providers`);
    return handleResponse(response);
  },

  async listModels(provider: string) {
    const response = await fetch(`${API_BASE_URL}/llm/providers/${provider}/models`);
    return handleResponse(response);
  },

  async generateVariants(data: unknown) {
    const response = await fetchWithTimeout(
      `${API_BASE_URL}/llm/generate`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      },
      180000 // 3 minutes for generating 3 variants
    );
    return handleResponse(response);
  },

  async iterate(data: unknown) {
    const response = await fetchWithTimeout(
      `${API_BASE_URL}/llm/iterate`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      },
      120000 // 2 minutes for iteration
    );
    return handleResponse(response);
  },

  // Export
  async exportPdf(resumeId: string, template = 'ats_classic') {
    const response = await fetch(
      `${API_BASE_URL}/export/${resumeId}/pdf?template=${template}`
    );
    if (!response.ok) {
      throw new ApiError(response.status, 'Failed to export PDF');
    }
    return response.blob();
  },

  async exportMarkdown(resumeId: string) {
    const response = await fetch(`${API_BASE_URL}/export/${resumeId}/markdown`);
    if (!response.ok) {
      throw new ApiError(response.status, 'Failed to export Markdown');
    }
    return response.text();
  },

  async listTemplates() {
    const response = await fetch(`${API_BASE_URL}/templates`);
    return handleResponse(response);
  },

  // Templates
  async getTemplateInfo(templateId: string) {
    const response = await fetch(`${API_BASE_URL}/templates/${templateId}`);
    return handleResponse(response);
  },

  getTemplatePreviewUrl(templateId: string): string {
    return `${API_BASE_URL}/templates/${templateId}/preview`;
  },

  async renderResumeHtml(resumeId: string, templateId = 'ats_classic'): Promise<string> {
    const response = await fetch(
      `${API_BASE_URL}/templates/render/${resumeId}?template_id=${templateId}`
    );
    if (!response.ok) {
      throw new ApiError(response.status, 'Failed to render resume');
    }
    return response.text();
  },

  async renderMasterResumeHtml(templateId = 'ats_classic'): Promise<string> {
    const response = await fetch(
      `${API_BASE_URL}/templates/render/master?template_id=${templateId}`
    );
    if (!response.ok) {
      throw new ApiError(response.status, 'Failed to render master resume');
    }
    return response.text();
  },

  getResumePreviewUrl(resumeId: string, templateId = 'ats_classic'): string {
    return `${API_BASE_URL}/templates/render/${resumeId}?template_id=${templateId}`;
  },

  // Documents
  async listDocuments() {
    const response = await fetch(`${API_BASE_URL}/documents`);
    return handleResponse(response);
  },

  async getDocument(docId: string) {
    const response = await fetch(`${API_BASE_URL}/documents/${docId}`);
    return handleResponse(response);
  },

  async uploadDocument(formData: FormData) {
    const response = await fetch(`${API_BASE_URL}/documents`, {
      method: 'POST',
      body: formData,
    });
    if (!response.ok) {
      const errorText = await response.text();
      throw new ApiError(response.status, errorText || 'Failed to upload document');
    }
    return handleResponse(response);
  },

  async deleteDocument(docId: string) {
    const response = await fetch(`${API_BASE_URL}/documents/${docId}`, {
      method: 'DELETE',
    });
    if (!response.ok) {
      throw new ApiError(response.status, 'Failed to delete document');
    }
  },

  async getDocumentsByIds(docIds: string[]) {
    const idsParam = docIds.map(id => `doc_ids=${id}`).join('&');
    const response = await fetch(`${API_BASE_URL}/documents/by-ids/?${idsParam}`);
    return handleResponse(response);
  },
};

export { ApiError, TimeoutError };
