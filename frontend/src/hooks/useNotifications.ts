import { useState, useEffect } from 'react'
import { listNotifications, markRead, markAllRead, listNotifications as fetchList } from '../api/notifications'

export function useNotifications() {
  const [unreadCount, setUnreadCount] = useState(0)
  const [notifications, setNotifications] = useState<any[]>([])

  const load = async () => {
    try {
      const data = await fetchList(1, true)
      setNotifications(data.items)
      setUnreadCount(data.unread_count)
    } catch {}
  }

  useEffect(() => { load() }, [])

  const read = async (id: string) => {
    await markRead(id)
    setUnreadCount(c => c - 1)
    load()
  }

  const readAll = async () => {
    await markAllRead()
    setUnreadCount(0)
    load()
  }

  return { unreadCount, notifications, load, read, readAll }
}
