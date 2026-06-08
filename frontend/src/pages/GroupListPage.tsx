import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { getMyGroups, createGroup } from '../api/social'
import client from '../api/client'

export default function GroupListPage() {
  const [groups, setGroups] = useState<any[]>([])
  const [showCreate, setShowCreate] = useState(false)
  const [createMode, setCreateMode] = useState<'collaborative' | 'agent_room'>('collaborative')
  const [name, setName] = useState('')
  const [desc, setDesc] = useState('')
  const [loading, setLoading] = useState(true)
  const [myAgents, setMyAgents] = useState<any[]>([])
  const [selectedAgents, setSelectedAgents] = useState<Set<string>>(new Set())

  const load = async () => {
    const d = await getMyGroups()
    setGroups(d.items)
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  const handleCreate = async () => {
    if (!name.trim()) return
    const body: any = { name, description: desc, group_type: createMode }
    if (createMode === 'agent_room') {
      body.agent_ids = [...selectedAgents]
    }
    const { data } = await client.post('/groups', body)
    setGroups((prev) => [data.group, ...prev])
    setName(''); setDesc(''); setShowCreate(false); setSelectedAgents(new Set()); setCreateMode('collaborative')
  }

  const loadAgents = async () => {
    const { data } = await client.get('/agents/personal')
    setMyAgents(data.items || [])
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-800">💬 群聊</h2>
        <button onClick={() => setShowCreate(!showCreate)}
          className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600">
          + 创建群组
        </button>
      </div>

      {showCreate && (
        <div className="bg-white rounded-xl p-5 shadow-sm mb-6 border border-primary-200">
          {/* Mode toggle */}
          <div className="flex gap-2 mb-4">
            <button onClick={() => setCreateMode('group')}
              className={`px-4 py-2 rounded-lg text-sm ${createMode === 'collaborative' ? 'bg-primary-500 text-white' : 'bg-gray-100 text-gray-600'}`}>
              👥 普通群
            </button>
            <button onClick={() => { setCreateMode('agent_room'); loadAgents() }}
              className={`px-4 py-2 rounded-lg text-sm ${createMode === 'agent_room' ? 'bg-primary-500 text-white' : 'bg-gray-100 text-gray-600'}`}>
              🤖 Agent群
            </button>
          </div>
          <input value={name} onChange={(e) => setName(e.target.value)}
            placeholder={createMode === 'agent_room' ? 'Agent群名称（如：晨间投研）' : '群组名称'} className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm mb-3 outline-none" />
          <input value={desc} onChange={(e) => setDesc(e.target.value)}
            placeholder="简介（可选）" className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm mb-3 outline-none" />

          {/* Agent selection for agent_room */}
          {createMode === 'agent_room' && (
            <div className="mb-3">
              <p className="text-xs text-gray-500 mb-2">选择加入的 Agent：</p>
              {myAgents.length === 0 ? (
                <p className="text-xs text-gray-400">暂无 Agent，先去 🦞 助手创建</p>
              ) : (
                <div className="flex flex-wrap gap-2 max-h-32 overflow-y-auto">
                  {myAgents.map((a: any) => (
                    <button key={a.id} onClick={() => {
                      const next = new Set(selectedAgents)
                      if (next.has(a.id)) next.delete(a.id)
                      else next.add(a.id)
                      setSelectedAgents(next)
                    }}
                    className={`px-3 py-1 rounded-full text-xs ${selectedAgents.has(a.id) ? 'bg-primary-100 text-primary-700 border border-primary-300' : 'bg-gray-100 text-gray-500 border border-gray-200'}`}>
                      🦞 {a.name}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          <div className="flex gap-2">
            <button onClick={handleCreate} className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm">创建</button>
            <button onClick={() => setShowCreate(false)} className="bg-gray-100 px-4 py-2 rounded-lg text-sm text-gray-600">取消</button>
          </div>
        </div>
      )}

      {loading ? (
        <div className="text-center py-12 text-gray-400">加载中...</div>
      ) : groups.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-xl">
          <div className="text-5xl mb-4">💬</div>
          <p className="text-gray-500">还没有加入任何群组</p>
          <button onClick={() => setShowCreate(true)}
            className="mt-4 bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600">
            创建第一个群组
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {groups.map((g: any) => (
            <Link key={g.id} to={`/groups/${g.id}`}
              className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 hover:shadow-md hover:border-primary-200 transition-all block">
              <div className="flex items-center gap-3 mb-3">
                <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-400 to-orange-400 flex items-center justify-center text-white font-bold text-lg">
                  {g.name[0]}
                </div>
                <div>
                  <h3 className="font-bold text-gray-800">{g.name}</h3>
                  <p className="text-xs text-gray-400">
                    {g.group_type === 'agent_room' ? '🤖 Agent群 · ' : ''}{g.role === 'owner' ? '群主' : g.role === 'admin' ? '管理员' : '成员'}
                  </p>
                </div>
              </div>
              {g.description && <p className="text-sm text-gray-500 line-clamp-2">{g.description}</p>}
              <div className="flex items-center gap-3 mt-3 text-xs text-gray-400">
                {g.openclaw_enabled ? <span className="text-green-600">🦞 AI已开启</span> : <span>🦞 AI未开启</span>}
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
