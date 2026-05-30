const WS_BASE = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000'

export function createWebSocketConnection(path: string): WebSocket {
  return new WebSocket(`${WS_BASE}${path}`)
}
