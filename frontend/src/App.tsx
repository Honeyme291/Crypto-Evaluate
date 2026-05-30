import { useEffect } from 'react'
import { AppLayout } from './components/layout/AppLayout'
import { useSessionStore } from './store/sessionStore'

export default function App() {
  const fetchSessions = useSessionStore(s => s.fetchSessions)

  useEffect(() => {
    fetchSessions()
  }, [fetchSessions])

  return <AppLayout />
}
