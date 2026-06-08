import client from './client'

export async function sendMessage(
  message: string,
  sessionId?: string,
  channel = 'web',
  engine = 'keyword',
  attachment?: { file_id: string; filename: string },
  agentId?: string,
) {
  const { data } = await client.post('/chat/send', {
    message,
    session_id: sessionId || '',
    channel,
    engine,
    agent_id: agentId || '',
    has_attachment: !!attachment,
    attachment_info: attachment || null,
  })
  return data
}

export async function uploadChatFile(file: File) {
  const form = new FormData()
  form.append('file', file)
  const { data } = await client.post('/files/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function getHistory(sessionId: string) {
  const { data } = await client.get(`/chat/history/${sessionId}`)
  return data
}
