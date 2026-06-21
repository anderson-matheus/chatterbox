// Integration test: exercises the REAL axios api layer against a mock network
// (MSW), instead of stubbing the api modules. This proves request URLs, params,
// payloads and response parsing all line up with the backend contract.
import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest'
import { getHistory, postMessage } from './chat'
import { createSession, deleteSession, listSessions } from './sessions'

const BASE = 'http://localhost:8000'

const server = setupServer(
  http.get(`${BASE}/chat/history`, ({ request }) => {
    const sessionId = new URL(request.url).searchParams.get('session_id')
    return HttpResponse.json({
      messages: [
        {
          id: 'm1',
          session_id: sessionId,
          role: 'user',
          content: 'oi',
          timestamp: '2026-06-20T00:00:00Z',
        },
      ],
    })
  }),
  http.post(`${BASE}/chat/message`, async ({ request }) => {
    const body = (await request.json()) as {
      session_id: string
      content: string
    }
    return HttpResponse.json({
      id: 'ai-1',
      session_id: body.session_id,
      role: 'ai',
      content: `eco: ${body.content}`,
      timestamp: '2026-06-20T00:00:01Z',
    })
  }),
  http.get(`${BASE}/sessions`, () =>
    HttpResponse.json({
      sessions: [
        {
          id: 's1',
          title: 'Primeira',
          created_at: '2026-06-20T00:00:00Z',
          updated_at: '2026-06-20T00:00:00Z',
          message_count: 2,
        },
      ],
    }),
  ),
  http.post(`${BASE}/sessions`, () =>
    HttpResponse.json(
      {
        id: 's2',
        title: null,
        created_at: '2026-06-20T00:00:02Z',
        updated_at: '2026-06-20T00:00:02Z',
        message_count: 0,
      },
      { status: 201 },
    ),
  ),
  http.delete(
    `${BASE}/sessions/:id`,
    () => new HttpResponse(null, { status: 204 }),
  ),
)

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }))
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

describe('api layer (via MSW)', () => {
  it('getHistory unwraps messages and forwards the session_id', async () => {
    const messages = await getHistory('abc')
    expect(messages).toHaveLength(1)
    expect(messages[0]).toMatchObject({ session_id: 'abc', content: 'oi' })
  })

  it('postMessage sends the payload and returns the AI message', async () => {
    const reply = await postMessage('abc', 'a terra é redonda?')
    expect(reply).toMatchObject({
      role: 'ai',
      content: 'eco: a terra é redonda?',
    })
  })

  it('listSessions unwraps the sessions array', async () => {
    const sessions = await listSessions()
    expect(sessions).toHaveLength(1)
    expect(sessions[0].title).toBe('Primeira')
  })

  it('createSession returns the new session', async () => {
    const session = await createSession()
    expect(session.id).toBe('s2')
    expect(session.message_count).toBe(0)
  })

  it('deleteSession resolves without throwing on 204', async () => {
    await expect(deleteSession('s1')).resolves.toBeUndefined()
  })
})
