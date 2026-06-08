import { useState, useCallback, useEffect } from 'react'
import { sendMessage } from '../api/chat'
import client from '../api/client'

interface Message {
  role: 'user' | 'assistant'
  text: string
  type?: string
  cards?: any[]
  metadata?: any
}

export function useChat(engine: string = 'keyword', agentId: string = '') {
  const [messages, setMessages] = useState<Message[]>([])
  const [sessionId, setSessionId] = useState<string>(() => {
    const key = agentId ? `chat_session_${agentId}` : 'chat_session_id'
    return sessionStorage.getItem(key) || ''
  })
  const [loading, setLoading] = useState(false)
  const [historyLoaded, setHistoryLoaded] = useState(false)

  // Reset when agent changes
  useEffect(() => {
    setMessages([])
    setSessionId('')
    setHistoryLoaded(false)
  }, [agentId])

  useEffect(() => {
    if (historyLoaded) return
    const storageKey = agentId ? `chat_session_${agentId}` : 'chat_session_id'
    client.get('/chat/session', { params: { agent_id: agentId || '' } }).then(({ data }) => {
      if (data.session) {
        setSessionId(data.session.id)
        sessionStorage.setItem(storageKey, data.session.id)
        setMessages(data.messages.map((m: any) => ({
          role: m.role,
          text: m.content,
          type: m.content_type,
          metadata: m.metadata,
        })))
      }
    }).catch(() => {}).finally(() => setHistoryLoaded(true))
  }, [historyLoaded, agentId])

  const send = useCallback(async (text: string, attachment?: { file_id: string; filename: string }) => {
    setMessages(prev => [...prev, {
      role: 'user',
      text: text || (attachment ? `📎 上传了 ${attachment.filename}` : ''),
    }])
    setLoading(true)
    try {
      const data = await sendMessage(text, sessionId, 'web', engine, attachment, agentId)
      setSessionId(data.session_id)
      const storageKey = agentId ? `chat_session_${agentId}` : 'chat_session_id'
      sessionStorage.setItem(storageKey, data.session_id)
      setMessages(prev => [...prev, {
        role: 'assistant',
        text: data.text || '',
        type: data.response_type,
        cards: data.cards,
        metadata: data,
      }])
    } finally {
      setLoading(false)
    }
  }, [sessionId, engine])

  return { messages, send, loading, sessionId, historyLoaded }
}
