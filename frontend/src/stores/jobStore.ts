import { create } from 'zustand';
import type { JobDescription } from '../types';

interface JobState {
  currentJob: JobDescription | null;
  jobHistory: JobDescription[];
  isLoading: boolean;
  error: string | null;

  setCurrentJob: (job: JobDescription | null) => void;
  addToHistory: (job: JobDescription) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  clearCurrentJob: () => void;
}

export const useJobStore = create<JobState>((set, get) => ({
  currentJob: null,
  jobHistory: [],
  isLoading: false,
  error: null,

  setCurrentJob: (job) => set({ currentJob: job }),

  addToHistory: (job) => {
    const { jobHistory } = get();
    // Avoid duplicates
    if (!jobHistory.find((j) => j.id === job.id)) {
      set({ jobHistory: [job, ...jobHistory].slice(0, 50) }); // Keep last 50
    }
  },

  setLoading: (loading) => set({ isLoading: loading }),

  setError: (error) => set({ error }),

  clearCurrentJob: () => set({ currentJob: null }),
}));
