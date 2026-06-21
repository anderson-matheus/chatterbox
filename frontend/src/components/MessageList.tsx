import { useEffect, useRef } from 'react'
import type { Message } from '../types'
import MessageBubble from './MessageBubble'
import TypingIndicator from './TypingIndicator'

interface MessageListProps {
  messages: Message[]
  streaming: string
  loading: boolean
}

export default function MessageList({
  messages,
  streaming,
  loading,
}: MessageListProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to the newest message, but only if the user is already near the
  // bottom — don't yank them away while they read older history.
  useEffect(() => {
    const container = containerRef.current
    if (!container) return
    const nearBottom =
      container.scrollHeight - container.scrollTop - container.clientHeight <
      120
    if (nearBottom) {
      bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages, streaming, loading])

  return (
    <div className="message-list" ref={containerRef}>
      {messages.length === 0 && !streaming && !loading && (
        <p className="empty-hint">
          Comece a conversa abaixo. Pergunte qualquer coisa sobre o formato da
          Terra. 🌍
        </p>
      )}

      {/* Live region announces only finalized messages (one announcement each). */}
      <div
        role="log"
        aria-live="polite"
        aria-atomic="false"
        aria-label="Mensagens do chat"
      >
        {messages.map((m) => (
          <MessageBubble key={m.id} role={m.role} content={m.content} />
        ))}
      </div>

      {/* The in-progress stream is kept OUT of the live region so screen readers
          aren't spammed token-by-token; it's announced once it lands above. */}
      {streaming && (
        <div aria-hidden="true">
          <MessageBubble role="ai" content={streaming} />
        </div>
      )}
      {loading && !streaming && <TypingIndicator />}
      <div ref={bottomRef} />
    </div>
  )
}
