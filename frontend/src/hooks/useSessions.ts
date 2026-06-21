import { useCallback, useEffect, useRef, useState } from 'react'
import { createSession, deleteSession, listSessions } from '../api/sessions'
import type { Session } from '../types'

const CURRENT_KEY = 'chatterbox_current_session'

function readCurrent(): string | null {
  try {
    return localStorage.getItem(CURRENT_KEY)
  } catch {
    return null
  }
}

function persistCurrent(id: string | null): void {
  try {
    if (id) localStorage.setItem(CURRENT_KEY, id)
  } catch {
    /* storage unavailable — keep the in-memory id only */
  }
}

export interface UseSessionsResult {
  sessions: Session[]
  currentId: string | null
  loading: boolean
  selectChat: (id: string) => void
  newChat: () => Promise<string>
  removeChat: (id: string) => Promise<void>
  refresh: () => Promise<void>
}

// Owns the list of chat sessions and which one is active.
// The backend generates session ids; we remember the last-used one in localStorage.
export function useSessions(): UseSessionsResult {
  const [sessions, setSessions] = useState<Session[]>([])
  const [currentId, setCurrentId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const mounted = useRef(true)

  const select = useCallback((id: string | null) => {
    setCurrentId(id)
    persistCurrent(id)
  }, [])

  // Initial load: fetch sessions, creating a first one if none exist.
  useEffect(() => {
    mounted.current = true
    ;(async () => {
      let list: Session[] = []
      try {
        list = await listSessions()
      } catch {
        /* backend unavailable — start with an empty list */
      }
      if (list.length === 0) {
        try {
          list = [await createSession()]
        } catch {
          /* leave empty; UI still renders and retries on New Chat */
        }
      }
      if (!mounted.current) return
      setSessions(list)
      const saved = readCurrent()
      const initial =
        list.find((s) => s.id === saved)?.id || list[0]?.id || null
      select(initial)
      setLoading(false)
    })()
    return () => {
      mounted.current = false
    }
  }, [select])

  const refresh = useCallback(async () => {
    try {
      const list = await listSessions()
      if (mounted.current) setSessions(list)
    } catch {
      /* keep the current list on a transient failure */
    }
  }, [])

  const newChat = useCallback(async () => {
    const session = await createSession()
    setSessions((prev) => [session, ...prev.filter((s) => s.id !== session.id)])
    select(session.id)
    return session.id
  }, [select])

  const removeChat = useCallback(
    async (id: string) => {
      await deleteSession(id)
      const remaining = sessions.filter((s) => s.id !== id)
      setSessions(remaining)
      if (id === currentId) {
        if (remaining.length > 0) {
          select(remaining[0].id)
        } else {
          await newChat()
        }
      }
    },
    [sessions, currentId, select, newChat],
  )

  return {
    sessions,
    currentId,
    loading,
    selectChat: select,
    newChat,
    removeChat,
    refresh,
  }
}
