import { useState } from 'react'
import { useSessionStore } from '../../store/sessionStore'
import { formatDistanceToNow } from 'date-fns'
import { zhCN } from 'date-fns/locale'

export function Sidebar() {
  const { sessions, activeSessionId, setActiveSession, createSession, deleteSession } =
    useSessionStore()
  const [hoveredId, setHoveredId] = useState<string | null>(null)

  return (
    <aside className="w-64 h-screen bg-gray-950 border-r border-gray-800 flex flex-col">
      <div className="flex items-center justify-between px-4 py-4 border-b border-gray-800">
        <h1 className="text-sm font-semibold text-gray-200 tracking-wide">会话历史</h1>
        <button
          onClick={() => createSession()}
          className="text-xs text-indigo-400 hover:text-indigo-300 px-2 py-1 rounded border border-indigo-800 hover:border-indigo-600 transition"
        >
          + 新建
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-2 py-2 space-y-1">
        {sessions.length === 0 && (
          <p className="text-xs text-gray-500 text-center mt-8">暂无会话，点击"新建"开始</p>
        )}
        {sessions.map(session => (
          <div
            key={session.id}
            onMouseEnter={() => setHoveredId(session.id)}
            onMouseLeave={() => setHoveredId(null)}
            onClick={() => setActiveSession(session.id)}
            className={`
              group relative flex items-start gap-2 px-3 py-2.5 rounded-lg cursor-pointer
              transition-colors duration-150
              ${activeSessionId === session.id
                ? 'bg-indigo-900/40 border border-indigo-700/50'
                : 'hover:bg-gray-800/60 border border-transparent'}
            `}
          >
            <span className="text-indigo-400 mt-0.5 flex-shrink-0">&#x2B21;</span>
            <div className="flex-1 min-w-0">
              <p className="text-sm text-gray-200 truncate font-medium">{session.title}</p>
              <p className="text-xs text-gray-500 mt-0.5">
                {formatDistanceToNow(new Date(session.updated_at), { addSuffix: true, locale: zhCN })}
              </p>
            </div>
            {hoveredId === session.id && (
              <button
                onClick={e => { e.stopPropagation(); deleteSession(session.id) }}
                className="flex-shrink-0 text-gray-600 hover:text-red-400 text-xs transition"
                title="删除会话"
              >
                &#x2715;
              </button>
            )}
          </div>
        ))}
      </nav>

      <div className="px-4 py-3 border-t border-gray-800">
        <p className="text-xs text-gray-600">PBC Crypto Agent v1.0</p>
      </div>
    </aside>
  )
}
