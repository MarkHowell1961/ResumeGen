import { useState, useRef, useEffect } from 'react';
import { api } from '../../services';
import { ChatMessage } from './ChatMessage';
import type { ChatMessage as ChatMessageType } from '../../types';

interface ChatPanelProps {
  variantId: string;
  jobId: string;
  llmProvider: string;
  model: string;
  onResumeUpdated: () => void;
}

export function ChatPanel({ variantId, jobId: _jobId, llmProvider, model, onResumeUpdated }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || sending) return;

    const userMessage: ChatMessageType = {
      role: 'user',
      content: input.trim(),
    };

    setSending(true);
    setError(null);

    try {
      setMessages((prev) => [...prev, userMessage]);
      setInput('');

      const response = await api.iterate({
        variant_id: variantId,
        instruction: userMessage.content,
        llm_provider: llmProvider,
        model: model,
      }) as any;

      const assistantMessage: ChatMessageType = {
        role: 'assistant',
        content: `Applied changes: ${response.changes_made?.join(', ') || 'No changes described'}`,
      };

      setMessages((prev) => [...prev, assistantMessage]);
      onResumeUpdated();
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to refine resume';
      setError(message);
    } finally {
      setSending(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="h-full flex flex-col">
      <div className="flex-1 overflow-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="flex items-center justify-center h-full text-gray-400 text-sm text-center">
            <div>
              <p className="mb-2">Refine your resume via chat</p>
              <p className="text-xs">Try: "Add more metrics to my achievements" or "Emphasize my leadership experience"</p>
            </div>
          </div>
        ) : (
          messages.map((msg, i) => (
            <ChatMessage
              key={i}
              role={msg.role as 'user' | 'assistant' | 'system'}
              content={msg.content}
            />
          ))
        )}

        {sending && (
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center">
              <span className="animate-spin h-4 w-4 border-2 border-gray-400 border-t-transparent rounded-full" />
            </div>
            <div className="bg-gray-100 rounded-2xl rounded-bl-md px-4 py-2">
              <span className="text-sm text-gray-500">Refining resume...</span>
            </div>
          </div>
        )}

        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <div className="p-4 border-t border-gray-100">
        <div className="flex gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Describe the changes you want..."
            rows={2}
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none"
            disabled={sending}
          />
          <button
            onClick={handleSend}
            disabled={sending || !input.trim()}
            className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 disabled:opacity-50 self-end"
          >
            {sending ? 'Sending...' : 'Send'}
          </button>
        </div>
      </div>
    </div>
  );
}
