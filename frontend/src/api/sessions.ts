import { apiClient } from './client'
import type { Session } from '../types/session'

export const listSessions = () =>
  apiClient.get<Session[]>('/api/sessions/').then(r => r.data)

export const createSession = (title: string) =>
  apiClient.post<Session>('/api/sessions/', { title }).then(r => r.data)

export const getSession = (id: string) =>
  apiClient.get<Session>(`/api/sessions/${id}`).then(r => r.data)

export const deleteSession = (id: string) =>
  apiClient.delete(`/api/sessions/${id}`)
