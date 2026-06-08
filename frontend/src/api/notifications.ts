import client from './client'

export async function listNotifications(page = 1, unreadOnly = false) {
  const { data } = await client.get(`/notifications?page=${page}&unread_only=${unreadOnly}`)
  return data
}

export async function markRead(id: string) {
  const { data } = await client.put(`/notifications/${id}/read`)
  return data
}

export async function markAllRead() {
  const { data } = await client.put('/notifications/read-all')
  return data
}
