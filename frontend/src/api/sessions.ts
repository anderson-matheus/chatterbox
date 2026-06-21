import client from './chat'
import type { Session } from '../types'

// Session CRUD. Reuses the shared axios client (baseURL + timeout) from api/chat.

export async function listSessions(): Promise<Session[]> {
  const { data } = await client.get<{ sessions: Session[] }>('/sessions')
  return data.sessions
}

export async function createSession(): Promise<Session> {
  const { data } = await client.post<Session>('/sessions')
  return data
}

export async function deleteSession(sessionId: string): Promise<void> {
  await client.delete(`/sessions/${encodeURIComponent(sessionId)}`)
}
