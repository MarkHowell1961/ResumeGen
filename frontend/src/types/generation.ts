import type { Resume } from './resume';

export type VariantFocus =
  | 'keyword_match'
  | 'experience_highlight'
  | 'skills_emphasis'
  | 'achievement_focus'
  | 'balanced';

export interface ResumeVariant {
  id: string;
  resume: Resume;
  focus: VariantFocus;
  matchScore?: number;
  highlights: string[];
}

export interface GenerationRequest {
  masterResumeId: string;
  jobId: string;
  documentIds: string[];
  llmProvider: string;
  model: string;
  numVariants: number;
  temperature: number;
}

export interface GenerationResponse {
  requestId: string;
  variants: ResumeVariant[];
  generationTimeMs: number;
  tokensUsed?: number;
  costEstimate?: number;
  createdAt: string;
}
