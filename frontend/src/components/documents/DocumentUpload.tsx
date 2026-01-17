import { useState, useRef } from 'react';
import { api } from '../../services';
import { useDocumentStore } from '../../stores';
import type { ReferenceDocument, DocumentType } from '../../types';

interface DocumentUploadProps {
  onUploadComplete?: (document: ReferenceDocument) => void;
}

const DOCUMENT_TYPE_LABELS: Record<DocumentType, string> = {
  brag_doc: 'Brag Document',
  cover_letter: 'Cover Letter',
  project_description: 'Project Description',
  certification: 'Certification',
  recommendation: 'Recommendation',
  other: 'Other',
};

export function DocumentUpload({ onUploadComplete }: DocumentUploadProps) {
  const [name, setName] = useState('');
  const [docType, setDocType] = useState<DocumentType>('brag_doc');
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const { addDocument } = useDocumentStore();

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
      if (!name) {
        setName(selectedFile.name.replace(/\.[^/.]+$/, ''));
      }
    }
  };

  const handleUpload = async () => {
    if (!name.trim()) {
      setError('Please enter a document name');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('name', name);
      formData.append('doc_type', docType);
      if (file) {
        formData.append('file', file);
      }

      const document = (await api.uploadDocument(formData)) as ReferenceDocument;
      addDocument(document);
      onUploadComplete?.(document);

      setName('');
      setFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to upload document';
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Document Name
        </label>
        <input
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g., My Brag Sheet, Q4 Achievements"
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Document Type
        </label>
        <select
          value={docType}
          onChange={(e) => setDocType(e.target.value as DocumentType)}
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          {Object.entries(DOCUMENT_TYPE_LABELS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          File (PDF, TXT, MD)
        </label>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.txt,.md,.text"
          onChange={handleFileChange}
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
        />
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      <button
        onClick={handleUpload}
        disabled={loading || !name.trim()}
        className="w-full py-2 bg-primary-600 text-white rounded-lg font-medium hover:bg-primary-700 disabled:opacity-50 flex items-center justify-center gap-2"
      >
        {loading ? (
          <>
            <span className="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full" />
            Uploading...
          </>
        ) : (
          'Upload Document'
        )}
      </button>
    </div>
  );
}
