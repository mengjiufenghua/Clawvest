import client from './client'

export async function listSpaceFiles(page = 1) {
  const { data } = await client.get(`/space?page=${page}`)
  return data
}

export async function uploadSpaceFile(file: File) {
  const form = new FormData()
  form.append('file', file)
  const { data } = await client.post('/space/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function deleteSpaceFile(fileId: string) {
  const { data } = await client.delete(`/space/${fileId}`)
  return data
}
