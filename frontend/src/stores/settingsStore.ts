import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { LLMProvider, ModelInfo } from '../types';

interface SettingsState {
  selectedProvider: LLMProvider;
  selectedModel: string;
  availableModels: ModelInfo[];
  temperature: number;
  apiKey: string;

  setProvider: (provider: LLMProvider) => void;
  setModel: (model: string) => void;
  setAvailableModels: (models: ModelInfo[]) => void;
  setTemperature: (temp: number) => void;
  setApiKey: (key: string) => void;
}

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set) => ({
      selectedProvider: 'opencode-zen',
      selectedModel: 'minimax-m2.1-free',
      availableModels: [],
      temperature: 0.7,
      apiKey: '',

      setProvider: (provider) => set({ selectedProvider: provider }),

      setModel: (model) => set({ selectedModel: model }),

      setAvailableModels: (models) => set({ availableModels: models }),

      setTemperature: (temp) => set({ temperature: temp }),

      setApiKey: (key) => set({ apiKey: key }),
    }),
    {
      name: 'resumegen-settings',
      partialize: (state) => ({
        selectedProvider: state.selectedProvider,
        selectedModel: state.selectedModel,
        temperature: state.temperature,
        // Don't persist API key for security
      }),
    }
  )
);
