import { useState, useRef, useEffect } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'
import client from '../api/client'

export default function FriendDMPage() {
  const { uid } = useParams<{ uid: string }>()
  const user = useAuthStore((s) => s.user)
  const [messages, setMessages] = useState<any[]>([])
  const [input, setInput] = useState('')
  const [friend, setFriend] = useState<any>(null)
  const [ws, setWs] = useState<WebSocket | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!uid) return
    // Load friend info and message history
    client.get(`/users/${uid}/profile`).then(({ data }) => setFriend(data.user))
    client.get(`/dm/history/${uid}`).then(({ data }) => setMessages(data.messages))

    const token = sessionStorage.getItem('token')
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const socket = new WebSocket(`${protocol}//${location.host}/api/dm/ws/${uid}?token=${token}`)
    socket.onmessage = (e) => {
      const data = JSON.parse(e.data)
      if (data.type === 'dm') setMessages(prev => [...prev, data.message])
    }
    setWs(socket)
    return () => socket.close()
  }, [uid])

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const sendMsg = () => {
    if (!input.trim() || !ws) return
    ws.send(JSON.stringify({ content: input }))
    setInput('')
  }

  if (!friend) return <div className="text-center py-12 text-gray-400">加载中...</div>

  return (
    <div className="flex flex-col h-[calc(100vh-100px)] bg-white rounded-xl shadow-sm overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-primary-500 to-purple-500 px-4 py-3 text-white flex items-center gap-3">
        <Link to="/friends" className="text-white/80 hover:text-white text-lg">←</Link>
        <Link to={`/profile/${uid}`} className="flex items-center gap-2 hover:opacity-80">
          <div className="w-8 h-8 rounded-full bg-white/30 flex items-center justify-center font-bold text-sm">
            {(friend.nickname || friend.username)[0]}
          </div>
          <span className="font-bold">{friend.nickname || friend.username}</span>
        </Link>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3 bg-gray-50">
        {messages.map((m: any, i: number) => (
          <div key={m.id || i} className={`flex ${m.from_uid === user?.id ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[70%] rounded-2xl px-3 py-2 text-sm ${
              m.from_uid === user?.id ? 'bg-primary-500 text-white rounded-br-md' : 'bg-white border border-gray-200 rounded-bl-md shadow-sm'
            }`}>
              {m.content}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="border-t px-4 py-3">
        <div className="flex gap-2">
          <input value={input} onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter') sendMsg() }}
            placeholder="发送消息..."
            className="flex-1 border border-gray-300 rounded-xl px-4 py-2 text-sm outline-none focus:ring-2 focus:ring-primary-500" />
          <button onClick={sendMsg}
            className="bg-primary-500 text-white px-4 py-2 rounded-xl text-sm font-medium hover:bg-primary-600">
            发送
          </button>
        </div>
      </div>
    </div>
  )
}

const location = typeof window !== 'undefined' ? window.location : { protocol: 'http:', host: 'localhost:5173' }
