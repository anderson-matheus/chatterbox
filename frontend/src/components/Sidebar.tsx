import type { Session } from '../types'

interface SidebarProps {
  sessions: Session[]
  currentId: string | null
  onSelect: (id: string) => void
  onNew: () => void
  onDelete: (id: string) => void
}

// Left rail: create a new chat and switch between existing ones.
export default function Sidebar({
  sessions,
  currentId,
  onSelect,
  onNew,
  onDelete,
}: SidebarProps) {
  return (
    <aside className="sidebar">
      <button type="button" className="new-chat-btn" onClick={onNew}>
        ➕ Nova conversa
      </button>

      <ul className="session-list">
        {sessions.map((s) => (
          <li
            key={s.id}
            className={`session-item ${s.id === currentId ? 'active' : ''}`}
          >
            <button
              type="button"
              className="session-select"
              onClick={() => onSelect(s.id)}
              title={s.title || 'Nova conversa'}
            >
              {s.title || 'Nova conversa'}
            </button>
            <button
              type="button"
              className="session-delete"
              aria-label="Apagar conversa"
              onClick={() => onDelete(s.id)}
            >
              🗑
            </button>
          </li>
        ))}
      </ul>
    </aside>
  )
}
