export type DocumentType =
  | 'brag_doc'
  | 'cover_letter'
  | 'project_description'
  | 'certification'
  | 'recommendation'
  | 'other';

export interface ReferenceDocument {
  id: string;
  name: string;
  document_type: DocumentType;
  content?: string;
  summary?: string;
  created_at: string;
  updated_at?: string;
}

export interface DocumentUploadRequest {
  name: string;
  document_type: DocumentType;
  content?: string;
}
