import type { ReactNode } from 'react';

interface LeftPanelProps {
  children?: ReactNode;
  width?: number;
}

export function LeftPanel({ children, width = 320 }: LeftPanelProps) {
  return (
    <aside
      style={{ width }}
      className="flex-shrink-0 bg-white border-r border-gray-200 flex flex-col overflow-hidden transition-all duration-75"
    >
      <div className="p-4 border-b border-gray-200">
        <h2 className="text-lg font-semibold text-gray-900">Resume Preview</h2>
      </div>
      <div className="flex-1 overflow-auto p-4">
        {children || (
          <div className="text-gray-500 text-sm">
            No resume loaded. Upload your master resume or create a new one to get started.
          </div>
        )}
      </div>
    </aside>
  );
}
