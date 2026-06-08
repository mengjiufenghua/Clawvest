import client from './client'

export async function register(username: string, password: string, nickname: string) {
  const { data } = await client.post('/auth/register', { username, password, nickname })
  return data
}

export async function login(username: string, password: string) {
  const { data } = await client.post('/auth/login', { username, password })
  return data
}

export async function setRole(role: string) {
  const { data } = await client.post('/auth/role', { role })
  return data
}

export async function getMe() {
  const { data } = await client.get('/auth/me')
  return data
}
