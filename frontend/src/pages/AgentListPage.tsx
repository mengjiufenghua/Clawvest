import { useState, useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import client from '../api/client'

export default function AgentListPage() {
  const [agents, setAgents] = useState<any[]>([])
  const [showCreate, setShowCreate] = useState(false)
  const [name, setName] = useState('')
  const [persona, setPersona] = useState('')
  const [loading, setLoading] = useState(true)
  const fileRef = useRef<HTMLInputElement>(null)

  const load = async () => {
    setLoading(true)
    const { data } = await client.get('/agents/personal')
    setAgents(data.items || [])
    setLoading(false)
  }
  useEffect(() => { load() }, [])

  const handleCreate = async () => {
    if (!name.trim()) return
    const { data } = await client.post('/agents/personal', { name, persona })
    setAgents(prev => [...prev, data.agent])
    setName(''); setPersona(''); setShowCreate(false)
  }

  const handleAvatar = async (agentId: string, file: File) => {
    const form = new FormData(); form.append('file', file)
    await client.post(`/agents/personal/${agentId}/avatar`, form, { headers: { 'Content-Type': 'multipart/form-data' } })
    load()
  }

  const handleDelete = async (id: string) => {
    if (!confirm('删除此 Agent？记忆将被清空。')) return
    await client.delete(`/agents/personal/${id}`)
    setAgents(prev => prev.filter(a => a.id !== id))
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-800">🤖 我的 Agent</h2>
        <button onClick={() => setShowCreate(!showCreate)}
          className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600">
          + 创建 Agent
        </button>
      </div>

      {showCreate && (
        <div className="bg-white rounded-xl p-5 shadow-sm border mb-6">
          <input value={name} onChange={e => setName(e.target.value)} placeholder="Agent 名称" className="w-full border rounded-lg px-3 py-2 text-sm mb-3 outline-none" />
          <input value={persona} onChange={e => setPersona(e.target.value)} placeholder="人格描述（如：你是一位资深投资分析师...）" className="w-full border rounded-lg px-3 py-2 text-sm mb-3 outline-none" />
          <div className="flex gap-2">
            <button onClick={handleCreate} className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm">创建</button>
            <button onClick={() => setShowCreate(false)} className="bg-gray-100 px-4 py-2 rounded-lg text-sm">取消</button>
          </div>
        </div>
      )}

      {loading ? <div className="text-center py-12 text-gray-400">加载中...</div>
      : agents.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-xl">
          <div className="text-5xl mb-4">🤖</div>
          <p className="text-gray-500 mb-2">还没有创建 Agent</p>
          <p className="text-gray-400 text-sm mb-4">创建专属 AI 助手，帮你分析项目、撰写报告</p>
          <button onClick={() => setShowCreate(true)} className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm">创建第一个 Agent</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {agents.map(a => (
            <Link key={a.id} to={`/agents/${a.id}`}
              className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 hover:shadow-md hover:border-primary-200 transition-all group block relative">
              <input ref={fileRef} type="file" accept="image/*" onChange={e => { const f = e.target.files?.[0]; if (f) handleAvatar(a.id, f) }} className="hidden" />
              <div className="flex items-center gap-3 mb-3">
                <div onClick={e => { e.preventDefault(); fileRef.current?.click() }}
                  className="w-12 h-12 rounded-full bg-gradient-to-br from-primary-400 to-orange-400 flex items-center justify-center text-white font-bold text-xl cursor-pointer hover:opacity-80"
                  title="点击更换头像">
                  {a.avatar && a.avatar.length > 10 ? (
                    <img src={a.avatar} className="w-full h-full rounded-full object-cover" alt="" />
                  ) : (a.avatar || '🤖')}
                </div>
                <div className="flex-1">
                  <h3 className="font-bold text-gray-800">{a.name}</h3>
                  <p className="text-xs text-gray-400">{a.lifecycle === 'active' ? '🟢 运行中' : '⏸ 已暂停'}</p>
                </div>
              </div>
              {a.persona && <p className="text-sm text-gray-500 line-clamp-2">{a.persona}</p>}
              <button onClick={e => { e.preventDefault(); handleDelete(a.id) }}
                className="absolute top-3 right-3 text-gray-300 hover:text-red-500 opacity-0 group-hover:opacity-100 text-sm">
                🗑
              </button>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
