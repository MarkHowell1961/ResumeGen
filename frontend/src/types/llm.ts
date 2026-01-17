export type LLMProvider = 'openrouter' | 'opencode' | 'opencode-zen' | 'claude_code';

export interface ModelInfo {
  id: string;
  name: string;
  provider: string;
  context_length: number;
  cost_per_1k_input?: number;
  cost_per_1k_output?: number;
  supports_streaming: boolean;
  description?: string;
  // Aliases for convenience (camelCase)
  contextLength?: number;
  costPer1kInput?: number;
  costPer1kOutput?: number;
  supportsStreaming?: boolean;
}

export interface LLMStatus {
  provider: LLMProvider;
  available: boolean;
  models: ModelInfo[];
  error?: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
}
