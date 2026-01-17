export interface JobBenefits {
  health_insurance?: {
    type: string;
    coverage?: string;
    details?: string;
  };
  retirement?: {
    type: string;
    details?: string;
  };
  time_off?: {
    type: string;
    details?: string;
  };
  other?: string[];
}

export interface JobDescription {
  id: string;
  url: string;
  title: string;
  company: string;
  location?: string | null;
  salary_range?: string | null;
  salaryRange?: string | null;
  job_type?: string | null;
  jobType?: string | null;
  remote?: string | null;
  description: string;
  requirements: string[];
  nice_to_have?: string[];
  niceToHave?: string[];
  responsibilities: string[];
  keywords: string[];
  skills_required?: string[];
  skillsRequired?: string[];
  benefits?: JobBenefits;
  raw_html?: string | null;
  scraped_at?: string;
  scrapedAt?: string;
}

export interface JobParseRequest {
  url: string;
}

export interface JobParseResponse {
  job: JobDescription;
  confidence: number;
  warnings: string[];
}

export interface JobManualInput {
  title: string;
  company: string;
  description: string;
  url?: string;
  location?: string;
  requirements?: string[];
}

export interface LLMJobParseRequest {
  url: string;
  provider?: string;
  model?: string;
}

export interface LLMJobParseResponse {
  job: JobDescription;
  confidence: number;
  extraction_method: string;
  ai_notes?: string;
  warnings: string[];
}
