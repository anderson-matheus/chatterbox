import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { Session } from '../types'

vi.mock('../api/sessions', () => ({
  listSessions: vi.fn(),
  createSession: vi.fn(),
  deleteSession: vi.fn(),
}))

import { createSession, deleteSession, listSessions } from '../api/sessions'
import { useSessions } from './useSessions'

const mockList = vi.mocked(listSessions)
const mockCreate = vi.mocked(createSession)
const mockDelete = vi.mocked(deleteSession)

const mkSession = (id: string, title: string | null = null): Session => ({
  id,
  title,
  created_at: '2026-06-20T00:00:00Z',
  updated_at: '2026-06-20T00:00:00Z',
  message_count: 0,
})

describe('useSessions', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('loads existing sessions and selects the newest by default', async () => {
    mockList.mockResolvedValue([mkSession('a'), mkSession('b')])

    const { result } = renderHook(() => useSessions())

    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.sessions).toHaveLength(2)
    expect(result.current.currentId).toBe('a')
    expect(mockCreate).not.toHaveBeenCalled()
  })

  it('auto-creates a first session when none exist', async () => {
    mockList.mockResolvedValue([])
    mockCreate.mockResolvedValue(mkSession('new'))

    const { result } = renderHook(() => useSessions())

    await waitFor(() => expect(result.current.currentId).toBe('new'))
    expect(mockCreate).toHaveBeenCalledTimes(1)
  })

  it('restores the last-used session from localStorage', async () => {
    localStorage.setItem('chatterbox_current_session', 'b')
    mockList.mockResolvedValue([mkSession('a'), mkSession('b')])

    const { result } = renderHook(() => useSessions())

    await waitFor(() => expect(result.current.currentId).toBe('b'))
  })

  it('newChat creates, prepends and selects', async () => {
    mockList.mockResolvedValue([mkSession('a')])
    mockCreate.mockResolvedValue(mkSession('z'))

    const { result } = renderHook(() => useSessions())
    await waitFor(() => expect(result.current.loading).toBe(false))

    await act(async () => {
      await result.current.newChat()
    })

    expect(result.current.currentId).toBe('z')
    expect(result.current.sessions[0].id).toBe('z')
  })

  it('removeChat deletes and switches to the remaining session', async () => {
    mockList.mockResolvedValue([mkSession('a'), mkSession('b')])
    mockDelete.mockResolvedValue(undefined)

    const { result } = renderHook(() => useSessions())
    await waitFor(() => expect(result.current.currentId).toBe('a'))

    await act(async () => {
      await result.current.removeChat('a')
    })

    expect(mockDelete).toHaveBeenCalledWith('a')
    expect(result.current.sessions.map((s) => s.id)).toEqual(['b'])
    expect(result.current.currentId).toBe('b')
  })
})
