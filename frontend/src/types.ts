// Shared domain types mirroring the backend API contract.

/** Role as displayed in the UI. The backend stores "user"/"ai". */
export type MessageRole = 'user' | 'ai'

/** A message normalized for rendering (see normalize() in useChat). */
export interface Message {
  id: string
  role: MessageRole
  content: string
}

/**
 * A message as returned by the REST/WebSocket API. The backend uses "ai" but
 * the OpenAI-shaped history can surface "assistant"; both are accepted here.
 */
export interface ApiMessage {
  id: string
  session_id: string
  role: MessageRole | 'assistant'
  content: string
  timestamp: string
}

/** A chat session's metadata (matches backend SessionOut). */
export interface Session {
  id: string
  title: string | null
  created_at: string
  updated_at: string
  message_count: number
}

/**
 * A frame pushed by the WebSocket route. Discriminated on `type`:
 *   chunk -> a streamed delta; done -> the finalized message; error -> failure.
 */
export type WsFrame =
  | { type: 'chunk'; delta: string }
  | { type: 'done'; message: ApiMessage }
  | { type: 'error'; detail: string }
