interface ChatMessageProps {
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp?: Date;
}

export function ChatMessage({ role, content, timestamp }: ChatMessageProps) {
  const isUser = role === 'user';
  const isSystem = role === 'system';

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div
        className={`
          max-w-[80%] rounded-2xl px-4 py-2
          ${isUser
            ? 'bg-primary-600 text-white rounded-br-md'
            : isSystem
            ? 'bg-gray-100 text-gray-600 text-sm'
            : 'bg-gray-100 text-gray-900 rounded-bl-md'
          }
        `}
      >
        <div className="whitespace-pre-wrap text-sm leading-relaxed">{content}</div>
        {timestamp && (
          <div className={`text-xs mt-1 ${isUser ? 'text-primary-200' : 'text-gray-400'}`}>
            {timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </div>
        )}
      </div>
    </div>
  );
}
