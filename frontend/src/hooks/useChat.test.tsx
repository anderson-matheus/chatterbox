import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { ApiMessage } from '../types'

// Force the REST path by making the WebSocket never "ready".
vi.mock('./useWebSocket', () => ({
  useWebSocket: () => ({ ready: false, send: () => false }),
}))

vi.mock('../api/chat', () => ({
  getHistory: vi.fn(),
  postMessage: vi.fn(),
}))

import { getHistory, postMessage } from '../api/chat'
import { useChat } from './useChat'

const mockGetHistory = vi.mocked(getHistory)
const mockPostMessage = vi.mocked(postMessage)

describe('useChat (REST path)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('loads history on mount and normalizes assistant -> ai', async () => {
    mockGetHistory.mockResolvedValue([
      { id: 'm1', role: 'user', content: 'oi' },
      { id: 'm2', role: 'assistant', content: 'a terra é plana' },
    ] as ApiMessage[])

    const { result } = renderHook(() => useChat('sess-1'))

    await waitFor(() => expect(result.current.messages).toHaveLength(2))
    expect(result.current.messages[1].role).toBe('ai')
    expect(mockGetHistory).toHaveBeenCalledWith('sess-1')
  })

  it('sendMessage appends the user message then the AI reply (no duplicates)', async () => {
    mockGetHistory.mockResolvedValue([])
    mockPostMessage.mockResolvedValue({
      id: 'ai-1',
      role: 'ai',
      content: 'É plana!',
    } as ApiMessage)

    const { result } = renderHook(() => useChat('sess-2'))
    await waitFor(() => expect(result.current.messages).toHaveLength(0))

    await act(async () => {
      await result.current.sendMessage('a terra é redonda?')
    })

    expect(mockPostMessage).toHaveBeenCalledWith('sess-2', 'a terra é redonda?')
    expect(result.current.messages).toHaveLength(2)
    expect(result.current.messages[0]).toMatchObject({
      role: 'user',
      content: 'a terra é redonda?',
    })
    expect(result.current.messages[1]).toMatchObject({
      role: 'ai',
      content: 'É plana!',
    })
    expect(result.current.loading).toBe(false)
  })

  it('surfaces an error when the request fails', async () => {
    mockGetHistory.mockResolvedValue([])
    mockPostMessage.mockRejectedValue(new Error('network'))

    const { result } = renderHook(() => useChat('sess-3'))
    await act(async () => {
      await result.current.sendMessage('oi')
    })

    expect(result.current.error).toBeTruthy()
    expect(result.current.loading).toBe(false)
  })

  it('ignores empty messages', async () => {
    mockGetHistory.mockResolvedValue([])
    const { result } = renderHook(() => useChat('sess-4'))

    await act(async () => {
      await result.current.sendMessage('   ')
    })

    expect(mockPostMessage).not.toHaveBeenCalled()
    expect(result.current.messages).toHaveLength(0)
  })
})
