import type { MessageRole } from '../types'

interface MessageBubbleProps {
  role: MessageRole
  content: string
}

// Presentational bubble. Alignment + color are driven purely by `role`:
// user -> right / primary; ai -> left / neutral grey (requirement 'b').
export default function MessageBubble({ role, content }: MessageBubbleProps) {
  const isUser = role === 'user'
  return (
    <div className={`bubble-row ${isUser ? 'right' : 'left'}`}>
      <div
        className={`bubble ${isUser ? 'bubble-user' : 'bubble-ai'}`}
        data-role={role}
      >
        {content}
      </div>
    </div>
  )
}
