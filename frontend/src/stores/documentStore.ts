import { create } from 'zustand';
import type { ReferenceDocument } from '../types';

interface DocumentState {
  documents: ReferenceDocument[];
  selectedDocumentIds: string[];
  isLoading: boolean;
  error: string | null;

  setDocuments: (documents: ReferenceDocument[]) => void;
  addDocument: (document: ReferenceDocument) => void;
  removeDocument: (docId: string) => void;
  toggleDocumentSelection: (docId: string) => void;
  setSelectedDocuments: (docIds: string[]) => void;
  clearSelection: () => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
}

export const useDocumentStore = create<DocumentState>((set, get) => ({
  documents: [],
  selectedDocumentIds: [],
  isLoading: false,
  error: null,

  setDocuments: (documents) => set({ documents }),

  addDocument: (document) => set((state) => ({
    documents: [...state.documents, document],
  })),

  removeDocument: (docId) => set((state) => ({
    documents: state.documents.filter((d) => d.id !== docId),
    selectedDocumentIds: state.selectedDocumentIds.filter((id) => id !== docId),
  })),

  toggleDocumentSelection: (docId) => {
    const { selectedDocumentIds } = get();
    if (selectedDocumentIds.includes(docId)) {
      set({ selectedDocumentIds: selectedDocumentIds.filter((id) => id !== docId) });
    } else {
      set({ selectedDocumentIds: [...selectedDocumentIds, docId] });
    }
  },

  setSelectedDocuments: (docIds) => set({ selectedDocumentIds: docIds }),

  clearSelection: () => set({ selectedDocumentIds: [] }),

  setLoading: (loading) => set({ isLoading: loading }),

  setError: (error) => set({ error }),
}));
