import ChatWindow from './components/ChatWindow'
import Sidebar from './components/Sidebar'
import { useSessions } from './hooks/useSessions'

export default function App() {
  const { sessions, currentId, selectChat, newChat, removeChat, refresh } =
    useSessions()

  return (
    <div className="app-layout">
      <Sidebar
        sessions={sessions}
        currentId={currentId}
        onSelect={selectChat}
        onNew={newChat}
        onDelete={removeChat}
      />
      {/* key={currentId} remounts on switch: resets chat state and reconnects the WS. */}
      {currentId && (
        <ChatWindow
          key={currentId}
          sessionId={currentId}
          onActivity={refresh}
        />
      )}
    </div>
  )
}
