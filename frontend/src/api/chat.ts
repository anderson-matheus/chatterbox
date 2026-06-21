import axios from 'axios'
import { API_URL } from '../config'
import type { ApiMessage } from '../types'

const client = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 60000,
})

export async function getHistory(sessionId: string): Promise<ApiMessage[]> {
  const { data } = await client.get<{ messages: ApiMessage[] }>(
    '/chat/history',
    {
      params: { session_id: sessionId },
    },
  )
  return data.messages
}

export async function postMessage(
  sessionId: string,
  content: string,
): Promise<ApiMessage> {
  const { data } = await client.post<ApiMessage>('/chat/message', {
    session_id: sessionId,
    content,
  })
  return data
}

export default client
