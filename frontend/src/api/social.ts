import client from './client'

// Users
export async function searchUsers(q: string) {
  const { data } = await client.get('/users/search', { params: { q } })
  return data
}

export async function getUserProfile(userId: string) {
  const { data } = await client.get(`/users/${userId}/profile`)
  return data
}

export async function getMyProfile() {
  const { data } = await client.get('/users/profile')
  return data
}

export async function updateMyProfile(body: { nickname?: string; bio?: string; title?: string }) {
  const { data } = await client.put('/users/profile', body)
  return data
}

// Friends
export async function sendFriendRequest(to_user_id: string, message = '') {
  const { data } = await client.post('/friends/request', { to_user_id, message })
  return data
}

export async function getFriendRequests() {
  const { data } = await client.get('/friends/requests')
  return data
}

export async function acceptRequest(reqId: string) {
  const { data } = await client.put(`/friends/requests/${reqId}/accept`)
  return data
}

export async function rejectRequest(reqId: string) {
  const { data } = await client.put(`/friends/requests/${reqId}/reject`)
  return data
}

export async function getFriends() {
  const { data } = await client.get('/friends')
  return data
}

export async function removeFriend(friendId: string) {
  const { data } = await client.delete(`/friends/${friendId}`)
  return data
}

// Groups
export async function createGroup(name: string, description = '') {
  const { data } = await client.post('/groups', { name, description })
  return data
}

export async function getMyGroups() {
  const { data } = await client.get('/groups')
  return data
}

export async function getGroup(groupId: string) {
  const { data } = await client.get(`/groups/${groupId}`)
  return data
}

export async function updateGroup(groupId: string, fields: any) {
  const { data } = await client.put(`/groups/${groupId}`, fields)
  return data
}

export async function inviteMembers(groupId: string, user_ids: string[]) {
  const { data } = await client.post(`/groups/${groupId}/members`, { user_ids })
  return data
}

export async function kickMember(groupId: string, userId: string) {
  const { data } = await client.delete(`/groups/${groupId}/members/${userId}`)
  return data
}

export async function setMemberRole(groupId: string, userId: string, role: string) {
  const { data } = await client.put(`/groups/${groupId}/members/${userId}/role`, { role })
  return data
}

export async function leaveGroup(groupId: string) {
  const { data } = await client.post(`/groups/${groupId}/leave`)
  return data
}

export async function getGroupMessages(groupId: string, beforeId = '') {
  const { data } = await client.get(`/groups/${groupId}/messages`, { params: { before_id: beforeId, limit: 50 } })
  return data
}
