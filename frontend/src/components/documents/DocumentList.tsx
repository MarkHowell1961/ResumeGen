import { useEffect } from 'react';
import { api } from '../../services';
import { useDocumentStore } from '../../stores';
import type { DocumentType } from '../../types';

interface DocumentListProps {
  selectable?: boolean;
  onDocumentClick?: (docId: string) => void;
}

const DOCUMENT_TYPE_LABELS: Record<DocumentType, string> = {
  brag_doc: 'Brag Document',
  cover_letter: 'Cover Letter',
  project_description: 'Project',
  certification: 'Certification',
  recommendation: 'Reference',
  other: 'Other',
};

export function DocumentList({ selectable = false, onDocumentClick }: DocumentListProps) {
  const { documents, selectedDocumentIds, isLoading, error, setDocuments, toggleDocumentSelection, setLoading, setError, removeDocument } =
    useDocumentStore();

  useEffect(() => {
    const fetchDocuments = async () => {
      setLoading(true);
      setError(null);
      try {
        const docs = (await api.listDocuments()) as any[];
        setDocuments(docs);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load documents');
      } finally {
        setLoading(false);
      }
    };

    fetchDocuments();
  }, [setDocuments, setLoading, setError]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <span className="animate-spin h-6 w-6 border-2 border-primary-600 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
        <p className="text-sm text-red-700">{error}</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
        <h4 className="font-medium text-blue-900">Master Resume vs Reference Documents</h4>
        <div className="mt-2 space-y-2 text-sm">
          <div className="flex items-start">
            <span className="mr-2 text-blue-600">📄</span>
            <div>
              <span className="font-medium text-blue-800">Master Resume:</span>
              <span className="text-blue-700 ml-1">
                Your source resume. Set one resume as "Master" in the Resumes tab.
                All variants are generated from it.
              </span>
            </div>
          </div>
          <div className="flex items-start">
            <span className="mr-2 text-blue-600">📎</span>
            <div>
              <span className="font-medium text-blue-800">Reference Documents:</span>
              <span className="text-blue-700 ml-1">
                Brag sheets, cover letters, project descriptions. Provide extra context
                for tailoring your resume to specific jobs.
              </span>
            </div>
          </div>
        </div>
      </div>

      {documents.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          <p>No documents uploaded yet.</p>
          <p className="text-sm mt-1">Upload brag documents, certifications, or other reference materials.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {documents.map((doc) => {
            const isSelected = selectedDocumentIds.includes(doc.id);
            const isSelectable = selectable || selectedDocumentIds.includes(doc.id);

            return (
              <div
                key={doc.id}
                onClick={() => {
                  if (selectable && toggleDocumentSelection) {
                    toggleDocumentSelection(doc.id);
                  }
                  onDocumentClick?.(doc.id);
                }}
                className={`
                  p-3 border rounded-lg cursor-pointer transition-colors
                  ${isSelectable && isSelected
                    ? 'border-primary-500 bg-primary-50'
                    : 'border-gray-200 hover:border-gray-300 bg-white'
                  }
                  ${selectable ? 'cursor-pointer' : 'cursor-default'}
                `}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="font-medium text-gray-900 truncate">{doc.name}</p>
                      <span className="text-xs px-2 py-0.5 bg-gray-100 text-gray-600 rounded">
                        {DOCUMENT_TYPE_LABELS[doc.document_type as DocumentType] || doc.document_type}
                      </span>
                    </div>
                    {doc.summary && (
                      <p className="text-sm text-gray-500 mt-1 line-clamp-2">{doc.summary}</p>
                    )}
                    <p className="text-xs text-gray-400 mt-1">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </p>
                  </div>

                  {!selectable && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        if (confirm('Delete this document?')) {
                          api.deleteDocument(doc.id).then(() => {
                            removeDocument(doc.id);
                          });
                        }
                      }}
                      className="text-gray-400 hover:text-red-500 p-1"
                      title="Delete document"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                      </svg>
                    </button>
                  )}

                  {selectable && isSelected && (
                    <div className="flex-shrink-0">
                      <svg className="w-5 h-5 text-primary-600" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                      </svg>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
