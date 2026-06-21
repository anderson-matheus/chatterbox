import { useRef, useState } from 'react'
import type { KeyboardEvent } from 'react'

interface MessageInputProps {
  onSend: (content: string) => void
  disabled: boolean
}

// Controlled input. Enter sends; Shift+Enter inserts a newline. Disabled while a
// request is in flight to prevent double-submits.
export default function MessageInput({ onSend, disabled }: MessageInputProps) {
  const [text, setText] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const submit = () => {
    const trimmed = text.trim()
    if (!trimmed || disabled) return
    onSend(trimmed)
    setText('')
    // Keep focus on the field so the next message can be typed straight away.
    textareaRef.current?.focus()
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submit()
    }
  }

  return (
    <div className="message-input">
      <textarea
        ref={textareaRef}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={disabled ? 'Carregando...' : 'Digite sua mensagem...'}
        disabled={disabled}
        rows={1}
        aria-label="Mensagem"
      />
      <button
        type="button"
        onClick={submit}
        disabled={disabled || !text.trim()}
      >
        Enviar
      </button>
    </div>
  )
}
