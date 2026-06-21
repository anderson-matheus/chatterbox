import { useCallback, useEffect, useRef, useState } from 'react'
import { getHistory, postMessage } from '../api/chat'
import type { ApiMessage, Message, WsFrame } from '../types'
import { useWebSocket } from './useWebSocket'

// Normalize any message to { id, role: 'user'|'ai', content }.
function normalize(message: ApiMessage): Message {
  return {
    id: message.id,
    role: message.role === 'assistant' ? 'ai' : message.role,
    content: message.content,
  }
}

export interface UseChatResult {
  messages: Message[]
  loading: boolean
  streaming: string
  error: string | null
  sendMessage: (rawContent: string) => Promise<void>
  wsReady: boolean
}

// Owns all chat state and decides between the WebSocket (streaming) and REST paths.
// Exactly one path appends each assistant reply, so messages are never duplicated.
export function useChat(sessionId: string | null): UseChatResult {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [streaming, setStreaming] = useState('') // in-progress assistant text
  const [error, setError] = useState<string | null>(null)
  const streamingRef = useRef('')

  const handleWsMessage = useCallback((frame: WsFrame) => {
    if (frame.type === 'chunk') {
      streamingRef.current += frame.delta
      setStreaming(streamingRef.current)
    } else if (frame.type === 'done') {
      const text = frame.message?.content ?? streamingRef.current
      streamingRef.current = ''
      setStreaming('')
      setMessages((prev) => [
        ...prev,
        {
          id: frame.message?.id || `ai-${Date.now()}`,
          role: 'ai',
          content: text,
        },
      ])
      setLoading(false)
    } else if (frame.type === 'error') {
      streamingRef.current = ''
      setStreaming('')
      setError(frame.detail || 'Erro no streaming')
      setLoading(false)
    }
  }, [])

  const { ready: wsReady, send: wsSend } = useWebSocket(
    sessionId,
    handleWsMessage,
  )

  // Load history on mount / when the session changes.
  useEffect(() => {
    if (!sessionId) return undefined
    let active = true
    getHistory(sessionId)
      .then((history) => {
        if (active) setMessages(history.map(normalize))
      })
      .catch(() => {
        /* empty/unavailable history is fine on first load */
      })
    return () => {
      active = false
    }
  }, [sessionId])

  const sendMessage = useCallback(
    async (rawContent: string) => {
      const content = rawContent.trim()
      if (!content || loading) return
      setError(null)
      setLoading(true)

      // Optimistically show the user's message immediately.
      setMessages((prev) => [
        ...prev,
        { id: `user-${Date.now()}`, role: 'user', content },
      ])

      // Prefer streaming over WebSocket; handleWsMessage will append the reply.
      if (wsReady && wsSend(content)) return

      // REST fallback (also the path when WS is unavailable).
      try {
        const reply = await postMessage(sessionId!, content)
        setMessages((prev) => [...prev, normalize(reply)])
      } catch {
        setError('Falha ao enviar mensagem. Tente novamente.')
      } finally {
        setLoading(false)
      }
    },
    [sessionId, loading, wsReady, wsSend],
  )

  return { messages, loading, streaming, error, sendMessage, wsReady }
}
