import { create } from 'zustand'
import { useSessionStore } from './sessionStore'
import { createWebSocketConnection } from '../hooks/useWebSocket'
import type { ExtractedPhase, PhaseTiming, TimingData, ToolCallEvent } from '../types/analysis'

interface AnalysisStore {
  // Input
  latexInput: string
  setLatexInput: (val: string) => void

  // Extracted phases (populated after backend parse)
  extractedPhases: ExtractedPhase[]
  extractionTitle: string | null

  // Per-phase timing results
  phaseTimings: Record<string, PhaseTiming>

  // Current phase tracking
  currentPhaseIndex: number
  phaseTotal: number

  // Overall state
  analysisText: string
  toolCalls: Array<ToolCallEvent & { result?: string }>
  isRunning: boolean
  timings: TimingData | null
  statusMessage: string
  error: string | null

  startAnalysis: () => void
  reset: () => void
}

export const useAnalysisStore = create<AnalysisStore>((set, get) => ({
  latexInput: '',
  extractedPhases: [],
  extractionTitle: null,
  phaseTimings: {},
  currentPhaseIndex: -1,
  phaseTotal: 0,
  analysisText: '',
  toolCalls: [],
  isRunning: false,
  timings: null,
  statusMessage: '',
  error: null,

  setLatexInput: (val) => set({ latexInput: val }),

  startAnalysis: () => {
    const sessionId = useSessionStore.getState().activeSessionId
    if (!sessionId) return
    if (get().isRunning) return

    set({
      isRunning: true,
      analysisText: '',
      toolCalls: [],
      timings: null,
      extractedPhases: [],
      extractionTitle: null,
      phaseTimings: {},
      currentPhaseIndex: -1,
      phaseTotal: 0,
      error: null,
      statusMessage: '连接中...',
    })

    const ws = createWebSocketConnection(`/ws/analysis/${sessionId}`)

    ws.onopen = () => {
      ws.send(JSON.stringify({ latex: get().latexInput }))
    }

    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data)
      switch (msg.event) {
        case 'status':
          set({
            statusMessage: msg.data.message,
            currentPhaseIndex: msg.data.phase_index ?? get().currentPhaseIndex,
            phaseTotal: msg.data.phase_total ?? get().phaseTotal,
          })
          break
        case 'phases_extracted':
          set({
            extractedPhases: msg.data.phases,
            extractionTitle: msg.data.title,
          })
          break
        case 'phase_timing':
          set(state => ({
            phaseTimings: {
              ...state.phaseTimings,
              [msg.data.phase_name]: msg.data,
            },
          }))
          break
        case 'tool_call':
          set(state => ({
            toolCalls: [...state.toolCalls, msg.data],
          }))
          break
        case 'tool_result': {
          const lastTool = msg.data.tool_name
          set(state => {
            const calls = [...state.toolCalls]
            let idx = -1
            for (let i = calls.length - 1; i >= 0; i--) {
              if (calls[i].tool_name === lastTool) { idx = i; break }
            }
            if (idx >= 0) {
              calls[idx] = { ...calls[idx], result: msg.data.result }
            }
            return { toolCalls: calls }
          })
          break
        }
        case 'analysis_text':
          set(state => ({ analysisText: state.analysisText + msg.data.text }))
          break
        case 'error':
          set({ error: msg.data.message })
          break
        case 'done':
          set({ isRunning: false, statusMessage: '' })
          useSessionStore.getState().fetchSessions()
          break
      }
    }

    ws.onerror = () => {
      set({ error: 'WebSocket 连接错误', isRunning: false })
    }
  },

  reset: () => set({
    latexInput: '',
    extractedPhases: [],
    extractionTitle: null,
    phaseTimings: {},
    currentPhaseIndex: -1,
    phaseTotal: 0,
    analysisText: '',
    toolCalls: [],
    isRunning: false,
    timings: null,
    statusMessage: '',
    error: null,
  }),
}))
