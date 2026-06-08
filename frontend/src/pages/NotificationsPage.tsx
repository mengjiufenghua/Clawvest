import { useState, useEffect } from 'react'
import { useNotifications } from '../hooks/useNotifications'
import { markAllRead } from '../api/notifications'

const TYPE_ICON: Record<string, string> = {
  comment: '💬', favorite: '❤️', status_change: '📋', bp_update: '📄', system: '🔔',
}

export default function NotificationsPage() {
  const { notifications, load, read } = useNotifications()

  const handleMarkAll = async () => {
    await markAllRead()
    load()
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-800">🔔 消息通知</h2>
        <button
          onClick={handleMarkAll}
          className="text-sm text-primary-600 hover:text-primary-700"
        >
          全部标为已读
        </button>
      </div>

      {notifications.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-xl">
          <div className="text-4xl mb-3">🔔</div>
          <p className="text-gray-500">暂无通知</p>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm divide-y divide-gray-100">
          {notifications.map((n: any) => (
            <div
              key={n.id}
              onClick={() => { if (!n.is_read) read(n.id) }}
              className={`flex items-start gap-4 px-5 py-4 cursor-pointer hover:bg-gray-50 transition-colors ${
                !n.is_read ? 'bg-primary-50/30' : ''
              }`}
            >
              <span className="text-xl mt-1">{TYPE_ICON[n.type] || '🔔'}</span>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className={`font-medium text-sm ${n.is_read ? 'text-gray-600' : 'text-gray-900'}`}>
                    {n.title}
                  </span>
                  {!n.is_read && <span className="w-2 h-2 rounded-full bg-red-500 flex-shrink-0" />}
                </div>
                <p className="text-sm text-gray-500 mt-0.5 line-clamp-1">{n.content}</p>
              </div>
              <span className="text-xs text-gray-400 flex-shrink-0">{n.created_at?.slice(0, 10)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
