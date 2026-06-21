import { useEffect, useRef, useState } from 'react'
import { WS_URL } from '../config'
import type { WsFrame } from '../types'

export interface UseWebSocketResult {
  ready: boolean
  send: (content: string) => boolean
}

// Manages a single WebSocket connection to /ws/chat with auto-reconnect.
// `onMessage` receives each parsed JSON frame from the server.
export function useWebSocket(
  sessionId: string | null,
  onMessage: (frame: WsFrame) => void,
): UseWebSocketResult {
  const socketRef = useRef<WebSocket | null>(null)
  const [ready, setReady] = useState(false)

  // Keep the latest callback without re-running the connect effect.
  const onMessageRef = useRef(onMessage)
  onMessageRef.current = onMessage

  useEffect(() => {
    if (!sessionId) return undefined

    let closedByUs = false
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null
    let attempts = 0

    function connect() {
      const url = `${WS_URL}/ws/chat?session_id=${encodeURIComponent(
        sessionId!,
      )}`
      let socket: WebSocket
      try {
        socket = new WebSocket(url)
      } catch {
        return
      }
      socketRef.current = socket

      socket.onopen = () => {
        attempts = 0
        setReady(true)
      }
      socket.onmessage = (event: MessageEvent<string>) => {
        try {
          onMessageRef.current?.(JSON.parse(event.data) as WsFrame)
        } catch {
          /* ignore malformed frame */
        }
      }
      socket.onerror = () => socket.close()
      socket.onclose = () => {
        setReady(false)
        if (closedByUs) return
        attempts += 1
        const delay = Math.min(1000 * 2 ** attempts, 10000) // capped backoff
        reconnectTimer = setTimeout(connect, delay)
      }
    }

    connect()

    // Cleanup guards against StrictMode double-mount and reconnect storms.
    return () => {
      closedByUs = true
      if (reconnectTimer) clearTimeout(reconnectTimer)
      socketRef.current?.close()
    }
  }, [sessionId])

  function send(content: string): boolean {
    const socket = socketRef.current
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ content }))
      return true
    }
    return false
  }

  return { ready, send }
}
