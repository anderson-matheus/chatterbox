import { useEffect } from 'react'
import { useChat } from '../hooks/useChat'
import MessageInput from './MessageInput'
import MessageList from './MessageList'
import ThemeToggle from './ThemeToggle'

interface ChatWindowProps {
  sessionId: string
  onActivity?: () => void
}

export default function ChatWindow({ sessionId, onActivity }: ChatWindowProps) {
  const { messages, loading, streaming, error, sendMessage, wsReady } =
    useChat(sessionId)

  // Refresh the sidebar when the conversation grows: the server sets the title
  // from the first user message and reorders sessions by last activity.
  useEffect(() => {
    if (messages.length > 0) onActivity?.()
  }, [messages.length, onActivity])

  return (
    <div className="chat-window">
      <header className="chat-header">
        <h1>🌍➡️🥏 ChatterBox</h1>
        <div className="chat-header-actions">
          <span className={`ws-badge ${wsReady ? 'on' : 'off'}`}>
            {wsReady ? 'streaming ao vivo' : 'modo REST'}
          </span>
          <ThemeToggle />
        </div>
      </header>

      <MessageList
        messages={messages}
        streaming={streaming}
        loading={loading}
      />

      {error && (
        <div className="error-bar" role="alert">
          {error}
        </div>
      )}

      <MessageInput onSend={sendMessage} disabled={loading} />
    </div>
  )
}
