import client from './client'

export async function addFavorite(projectId: string) {
  const { data } = await client.post(`/projects/${projectId}/favorite`)
  return data
}

export async function removeFavorite(projectId: string) {
  const { data } = await client.delete(`/projects/${projectId}/favorite`)
  return data
}

export async function checkFavorite(projectId: string) {
  const { data } = await client.get(`/projects/${projectId}/favorite`)
  return data
}

export async function listFavorites(page = 1, pageSize = 12) {
  const { data } = await client.get(`/favorites?page=${page}&page_size=${pageSize}`)
  return data
}
