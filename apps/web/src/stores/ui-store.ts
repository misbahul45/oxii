'use client'

import { create } from 'zustand'

type UiState = {
  copilotDraft: string
  selectedJobId: string | null
  setCopilotDraft: (draft: string) => void
  clearCopilotDraft: () => void
  setSelectedJobId: (jobId: string | null) => void
}

export const useUiStore = create<UiState>((set) => ({
  copilotDraft: '',
  selectedJobId: null,
  setCopilotDraft: (copilotDraft) => set({ copilotDraft }),
  clearCopilotDraft: () => set({ copilotDraft: '' }),
  setSelectedJobId: (selectedJobId) => set({ selectedJobId }),
}))
