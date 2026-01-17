import { create } from 'zustand';
import type { ChatMessage } from '../types';

interface ChatState {
  messages: ChatMessage[];
  isStreaming: boolean;
  currentInput: string;

  addMessage: (message: ChatMessage) => void;
  setMessages: (messages: ChatMessage[]) => void;
  setStreaming: (streaming: boolean) => void;
  setInput: (input: string) => void;
  clearChat: () => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  messages: [],
  isStreaming: false,
  currentInput: '',

  addMessage: (message) => {
    const { messages } = get();
    set({ messages: [...messages, message] });
  },

  setMessages: (messages) => set({ messages }),

  setStreaming: (streaming) => set({ isStreaming: streaming }),

  setInput: (input) => set({ currentInput: input }),

  clearChat: () => set({ messages: [], currentInput: '' }),
}));
