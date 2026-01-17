import type { ReactNode } from 'react';

interface CenterPanelProps {
  children?: ReactNode;
}

export function CenterPanel({ children }: CenterPanelProps) {
  return (
    <main className="flex-1 flex flex-col overflow-hidden bg-gray-50">
      <div className="p-4 border-b border-gray-200 bg-white">
        <h2 className="text-lg font-semibold text-gray-900">Resume Variants</h2>
        <p className="text-sm text-gray-500">
          Use arrow keys to navigate between variants. Press Enter to select.
        </p>
      </div>
      <div className="flex-1 overflow-auto p-4 flex items-center justify-center">
        {children || (
          <div className="text-center text-gray-500">
            <div className="mb-4">
              <svg
                className="mx-auto h-12 w-12 text-gray-400"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
            </div>
            <p className="text-sm">
              Enter a job URL and click Generate to create tailored resume variants.
            </p>
          </div>
        )}
      </div>
    </main>
  );
}
