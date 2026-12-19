import { useEffect, useRef } from 'react'
import { WS_URL } from '../services/api'

export function useRealtime(onEvent: (type: string, payload: any) => void) {
  const latest = useRef(onEvent); latest.current = onEvent
  useEffect(() => {
    const socket = new WebSocket(WS_URL)
    socket.onmessage = (message) => { try { const event = JSON.parse(message.data); latest.current(event.type, event.payload) } catch { /* malformed packet */ } }
    const heartbeat = window.setInterval(() => { if (socket.readyState === WebSocket.OPEN) socket.send('ping') }, 20000)
    return () => { window.clearInterval(heartbeat); socket.close() }
  }, [])
}

