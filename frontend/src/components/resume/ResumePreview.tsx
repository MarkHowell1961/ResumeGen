import { useEffect, useState } from 'react';
import { api } from '../../services';

interface ResumePreviewProps {
  resumeId?: string;
  templateId?: string;
  showSampleOnEmpty?: boolean;
}

export function ResumePreview({
  resumeId,
  templateId = 'ats_classic',
  showSampleOnEmpty = true,
}: ResumePreviewProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  useEffect(() => {
    if (resumeId) {
      // Show actual resume preview
      setPreviewUrl(api.getResumePreviewUrl(resumeId, templateId));
      setError(null);
    } else if (showSampleOnEmpty) {
      // Show template preview with sample data
      setPreviewUrl(api.getTemplatePreviewUrl(templateId));
      setError(null);
    } else {
      setPreviewUrl(null);
    }
  }, [resumeId, templateId, showSampleOnEmpty]);

  if (!previewUrl && !showSampleOnEmpty) {
    return (
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 h-full">
        <div className="text-center py-8">
          <div className="mb-4">
            <svg
              className="mx-auto h-16 w-16 text-gray-300"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1}
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
          </div>
          <h3 className="text-sm font-medium text-gray-900 mb-1">No Resume Loaded</h3>
          <p className="text-xs text-gray-500">
            Upload or create your master resume to get started
          </p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-lg shadow-sm border border-red-200 p-4 h-full">
        <div className="text-center py-8">
          <div className="mb-4">
            <svg
              className="mx-auto h-12 w-12 text-red-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.068 16.5c-.77.833.192 2.5 1.732 2.5z"
              />
            </svg>
          </div>
          <h3 className="text-sm font-medium text-red-900 mb-1">Error Loading Preview</h3>
          <p className="text-xs text-red-600">{error}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow-sm border border-gray-200 h-full flex flex-col overflow-hidden">
      {loading && (
        <div className="absolute inset-0 bg-white/80 flex items-center justify-center z-10">
          <div className="animate-spin h-8 w-8 border-2 border-primary-600 border-t-transparent rounded-full" />
        </div>
      )}
      <div className="flex-1 overflow-hidden">
        <iframe
          src={previewUrl || undefined}
          className="w-full h-full border-0"
          title="Resume Preview"
          onLoad={() => setLoading(false)}
          onError={() => {
            setLoading(false);
            setError('Failed to load preview');
          }}
          sandbox="allow-same-origin"
        />
      </div>
    </div>
  );
}
