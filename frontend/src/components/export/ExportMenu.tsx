import { useState } from 'react';
import { api } from '../../services';

interface ExportMenuProps {
  resumeId: string;
  resumeName: string;
  disabled?: boolean;
}

type ExportFormat = 'pdf' | 'markdown' | 'html';

export function ExportMenu({ resumeId, resumeName, disabled = false }: ExportMenuProps) {
  const [exporting, setExporting] = useState<ExportFormat | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleExport = async (format: ExportFormat) => {
    if (exporting) return;

    setExporting(format);
    setError(null);

    try {
      let data: Blob | string;
      let mimeType: string;
      let extension: string;

      switch (format) {
        case 'pdf':
          data = await api.exportPdf(resumeId);
          mimeType = 'application/pdf';
          extension = 'pdf';
          break;
        case 'markdown':
          data = await api.exportMarkdown(resumeId);
          mimeType = 'text/markdown';
          extension = 'md';
          break;
        case 'html':
          data = await api.renderResumeHtml(resumeId);
          mimeType = 'text/html';
          extension = 'html';
          break;
        default:
          throw new Error(`Unknown format: ${format}`);
      }

      const safeName = resumeName.replace(/[^a-zA-Z0-9]/g, '_').toLowerCase();
      const filename = `${safeName}_${format}.${extension}`;

      const blob = new Blob([data], { type: mimeType });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (err) {
      const message = err instanceof Error ? err.message : `Failed to export ${format}`;
      setError(message);
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="relative group">
      <button
        disabled={disabled}
        className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200 disabled:opacity-50 flex items-center gap-2"
      >
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
        </svg>
        Export
      </button>

      <div className="absolute right-0 top-full mt-1 w-48 bg-white rounded-lg shadow-lg border border-gray-200 py-1 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-10">
        <button
          onClick={() => handleExport('pdf')}
          disabled={disabled || exporting !== null}
          className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50 flex items-center gap-2"
        >
          {exporting === 'pdf' ? (
            <span className="animate-spin h-4 w-4 border-2 border-gray-400 border-t-transparent rounded-full" />
          ) : (
            <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
            </svg>
          )}
          Export as PDF
        </button>

        <button
          onClick={() => handleExport('markdown')}
          disabled={disabled || exporting !== null}
          className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50 flex items-center gap-2"
        >
          {exporting === 'markdown' ? (
            <span className="animate-spin h-4 w-4 border-2 border-gray-400 border-t-transparent rounded-full" />
          ) : (
            <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          )}
          Export as Markdown
        </button>

        <button
          onClick={() => handleExport('html')}
          disabled={disabled || exporting !== null}
          className="w-full px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50 flex items-center gap-2"
        >
          {exporting === 'html' ? (
            <span className="animate-spin h-4 w-4 border-2 border-gray-400 border-t-transparent rounded-full" />
          ) : (
            <svg className="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
          )}
          Export as HTML
        </button>
      </div>

      {error && (
        <div className="absolute right-0 top-full mt-1 w-64 p-2 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700 z-20">
          {error}
        </div>
      )}
    </div>
  );
}
