import { create } from 'zustand';
import type { Resume, ResumeVariant } from '../types';

interface ResumeState {
  masterResume: Resume | null;
  currentVariants: ResumeVariant[];
  selectedVariantIndex: number;
  isLoading: boolean;
  error: string | null;

  setMasterResume: (resume: Resume | null) => void;
  setVariants: (variants: ResumeVariant[]) => void;
  selectVariant: (index: number) => void;
  nextVariant: () => void;
  prevVariant: () => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  clearVariants: () => void;
}

export const useResumeStore = create<ResumeState>((set, get) => ({
  masterResume: null,
  currentVariants: [],
  selectedVariantIndex: 0,
  isLoading: false,
  error: null,

  setMasterResume: (resume) => set({ masterResume: resume }),

  setVariants: (variants) => set({ currentVariants: variants, selectedVariantIndex: 0 }),

  selectVariant: (index) => {
    const { currentVariants } = get();
    if (index >= 0 && index < currentVariants.length) {
      set({ selectedVariantIndex: index });
    }
  },

  nextVariant: () => {
    const { currentVariants, selectedVariantIndex } = get();
    const nextIndex = (selectedVariantIndex + 1) % currentVariants.length;
    set({ selectedVariantIndex: nextIndex });
  },

  prevVariant: () => {
    const { currentVariants, selectedVariantIndex } = get();
    const prevIndex = selectedVariantIndex === 0 ? currentVariants.length - 1 : selectedVariantIndex - 1;
    set({ selectedVariantIndex: prevIndex });
  },

  setLoading: (loading) => set({ isLoading: loading }),

  setError: (error) => set({ error }),

  clearVariants: () => set({ currentVariants: [], selectedVariantIndex: 0 }),
}));
