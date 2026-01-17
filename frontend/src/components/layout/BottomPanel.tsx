import type { ReactNode } from 'react';

interface BottomPanelProps {
  children?: ReactNode;
}

export function BottomPanel({ children }: BottomPanelProps) {
  return (
    <div className="h-64 flex-shrink-0 bg-white border-t border-gray-200 flex flex-col">
      <div className="px-4 py-2 border-b border-gray-200 flex items-center justify-between">
        <h2 className="text-sm font-semibold text-gray-900">Chat</h2>
        <span className="text-xs text-gray-500">Refine your resume through conversation</span>
      </div>
      <div className="flex-1 overflow-hidden">
        {children || <DefaultChatContent />}
      </div>
    </div>
  );
}

function DefaultChatContent() {
  return (
    <div className="h-full flex flex-col">
      <div className="flex-1 overflow-auto p-4">
        <p className="text-gray-500 text-sm">
          Select a resume variant and use the chat to request modifications.
        </p>
      </div>
      <div className="p-4 border-t border-gray-100">
        <div className="flex gap-2">
          <input
            type="text"
            placeholder="Type a message to refine the resume..."
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
            disabled
          />
          <button
            className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed"
            disabled
          >
            Send
          </button>
        </div>
      </div>
    </div>
  );
}
