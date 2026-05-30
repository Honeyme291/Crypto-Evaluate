import { create } from 'zustand'
import * as sessionsApi from '../api/sessions'
import type { Session } from '../types/session'

interface SessionStore {
  sessions: Session[]
  activeSessionId: string | null
  isLoading: boolean

  fetchSessions: () => Promise<void>
  createSession: (title?: string) => Promise<void>
  setActiveSession: (id: string) => void
  deleteSession: (id: string) => Promise<void>
}

export const useSessionStore = create<SessionStore>((set, get) => ({
  sessions: [],
  activeSessionId: null,
  isLoading: false,

  fetchSessions: async () => {
    set({ isLoading: true })
    try {
      const sessions = await sessionsApi.listSessions()
      set({ sessions })
      if (sessions.length > 0 && !get().activeSessionId) {
        set({ activeSessionId: sessions[0].id })
      }
    } finally {
      set({ isLoading: false })
    }
  },

  createSession: async (title = '新会话') => {
    const session = await sessionsApi.createSession(title)
    set(state => ({
      sessions: [session, ...state.sessions],
      activeSessionId: session.id,
    }))
  },

  setActiveSession: (id) => set({ activeSessionId: id }),

  deleteSession: async (id) => {
    await sessionsApi.deleteSession(id)
    set(state => {
      const newSessions = state.sessions.filter(s => s.id !== id)
      return {
        sessions: newSessions,
        activeSessionId:
          state.activeSessionId === id
            ? (newSessions[0]?.id ?? null)
            : state.activeSessionId,
      }
    })
  },
}))
