import { useState, useRef, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { useAuthStore } from '../store/authStore'
import {
  getGroup, getGroupMessages, updateGroup, inviteMembers, kickMember,
  setMemberRole, leaveGroup, getFriends, createGroup,
} from '../api/social'
import client from '../api/client'

export default function GroupChatPage() {
  const { id } = useParams<{ id: string }>()
  const user = useAuthStore((s) => s.user)
  const [group, setGroup] = useState<any>(null)
  const [messages, setMessages] = useState<any[]>([])
  const [input, setInput] = useState('')
  const [ws, setWs] = useState<WebSocket | null>(null)
  const [showMembers, setShowMembers] = useState(false)
  const [showInvite, setShowInvite] = useState(false)
  const [friends, setFriends] = useState<any[]>([])
  const [showFolderSettings, setShowFolderSettings] = useState(false)
  const [privateFolders, setPrivateFolders] = useState<any[]>([])
  const [allowedFolderIds, setAllowedFolderIds] = useState<Set<string>>(new Set())
  const [allowedFolders, setAllowedFolders] = useState<Record<string, string>>({})
  const [showAgents, setShowAgents] = useState(false)
  const [agents, setAgents] = useState<any[]>([])
  const [newAgentName, setNewAgentName] = useState('')
  const [newAgentPrompt, setNewAgentPrompt] = useState('')
  const [newAgentPvt, setNewAgentPvt] = useState('public')
  const [newAgentProvider, setNewAgentProvider] = useState('openclaw')
  const [llmRegistry, setLlmRegistry] = useState<any[]>([])
  const [newAgentLLM, setNewAgentLLM] = useState('')
  const [agentSettings, setAgentSettings] = useState<any>(null)
  const [allSkills, setAllSkills] = useState<any[]>([])
  const [agentSkillSet, setAgentSkillSet] = useState<Set<string>>(new Set())
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!id || !user) return
    getGroup(id).then((d) => setGroup(d.group))
    getGroupMessages(id).then((d) => setMessages(d.messages))
    client.get(`/groups/${id}/agents`).then((r: any) => setAgents(r.data.items)).catch(() => {})
    client.get('/agents/personal/llm-registry').then(({ data }) => setLlmRegistry(data.items || [])).catch(() => {})
    const token = sessionStorage.getItem('token')
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    // Connect directly to backend for WebSocket (Vite proxy has issues with ws upgrade)
    const wsHost = 'localhost:8000'
    const socket = new WebSocket(`${protocol}//${wsHost}/ws/group/${id}?token=${token}`)
    socket.onmessage = (e) => {
      const data = JSON.parse(e.data)
      if (data.type === 'group_message') {
        setMessages((prev) => [...prev, data.message])
      }
    }
    setWs(socket)
    return () => socket.close()
  }, [id, user])

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const sendMsg = () => {
    if (!input.trim() || !ws) return
    ws.send(JSON.stringify({ type: 'message', content: input }))
    setInput('')
  }

  const toggleOpenClaw = async () => {
    if (!group) return
    await updateGroup(group.id, { openclaw_enabled: group.openclaw_enabled ? 0 : 1 })
    setGroup({ ...group, openclaw_enabled: !group.openclaw_enabled })
  }

  const handleInvite = async (uid: string) => {
    if (!group) return
    const item = friends.find((f: any) => f.friend_id === uid)
    if (item?._isAgent) {
      // Personal agent joins as a member (not group agent)
      await client.post(`/groups/${group.id}/invite-agent`, { agent_id: uid, agent_name: (item.nickname || '').replace('🦞 ', '') })
    } else {
      await inviteMembers(group.id, [uid])
    }
    getGroup(group.id).then((d) => setGroup(d.group))
    setShowInvite(false)
  }

  const loadFolderSettings = async () => {
    if (!group) return
    try {
      const [foldersRes, settingsRes] = await Promise.all([
        client.get('/space/folders'),
        client.get(`/groups/${group.id}/folder-settings`),
      ])
      setPrivateFolders((foldersRes.data.items || []).filter((f: any) => !f.is_public))
      setAllowedFolders(settingsRes.data.allowed_folders || {})
    } catch {}
  }

  const toggleFolderAccess = (folderId: string) => {
    const next = { ...allowedFolders }
    if (next[folderId]) { delete next[folderId] }
    else { next[folderId] = 'deep_analyze' }
    setAllowedFolders(next)
  }
  const setFolderLevel = (folderId: string, level: string) => {
    setAllowedFolders(prev => ({ ...prev, [folderId]: level }))
  }
  const saveFolderSettings = async () => {
    if (!group) return
    await client.put(`/groups/${group.id}/folder-settings`, { allowed_folders: allowedFolders })
    setShowFolderSettings(false)
  }

  const loadAgents = async () => {
    if (!group) return
    try { const r = await client.get(`/groups/${group.id}/agents`); setAgents(r.data.items) } catch {}
  }
  const openAgentSettings = async (a: any) => {
    if (!group) return
    const [sRes, aRes] = await Promise.all([
      client.get('/skills/catalog', { params: { scope: 'group' } }),
      client.get(`/groups/${group.id}/agents/${a.id}/skills`),
    ])
    // Group agents see global catalog directly — no install needed
    setAllSkills(sRes.data.items || [])
    setAgentSkillSet(new Set(aRes.data.enabled_skills || []))
    setAgentSettings(a)
  }

  const saveAgentSettings = async () => {
    if (!group || !agentSettings) return
    await client.put(`/groups/${group.id}/agents/${agentSettings.id}/skills`, { enabled_skills: [...agentSkillSet] })
    setAgentSettings(null)
    loadAgents()
  }

  const createAgent = async () => {
    if (!group || !newAgentName.trim()) return
    await client.post(`/groups/${group.id}/agents`, { name: newAgentName, system_prompt: newAgentPrompt, visibility: newAgentPvt, provider_type: newAgentProvider })
    setNewAgentName(''); setNewAgentPrompt(''); setNewAgentPvt('public'); setNewAgentProvider('openclaw'); loadAgents()
  }
  const deleteAgent = async (aid: string) => {
    if (!group || !confirm('删除此Agent？')) return
    await client.delete(`/groups/${group.id}/agents/${aid}`)
    loadAgents()
  }
  const handleDeleteGroup = async () => {
    if (!group || !confirm(`确定删除群组「${group.name}」？此操作不可撤销。`)) return
    await client.delete(`/groups/${group.id}`)
    window.location.href = '/groups'
  }

  if (!group) return <div className="text-center py-12 text-gray-500">加载中...</div>
  const myRole = group.my_role || group.members?.find((m: any) => m.user_id === user?.id)?.role || ''

  return (
    <div className="flex gap-4 h-[calc(100vh-100px)]">
      {/* Chat area */}
      <div className="flex-1 flex flex-col bg-white rounded-xl shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b flex items-center justify-between">
          <div>
            <h2 className="font-bold text-gray-800">{group.name}</h2>
            <p className="text-xs text-gray-400">{group.members?.length || 0} 人</p>
          </div>
          <div className="flex gap-2">
            <button onClick={() => { setShowFolderSettings(!showFolderSettings); if (!showFolderSettings) loadFolderSettings() }}
              className="text-xs px-2 py-1 bg-gray-100 rounded text-gray-600 hover:bg-gray-200" title="AI文件夹访问设置">
              ⚙️
            </button>
            {myRole === 'owner' && (
              <button onClick={toggleOpenClaw} className={`text-xs px-2 py-1 rounded ${group.openclaw_enabled ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                {group.openclaw_enabled ? '🦞 AI已开' : '🦞 开启AI'}
              </button>
            )}
            <button onClick={() => { setShowMembers(!showMembers); if (!showMembers) { setShowAgents(false) } }} className="text-xs px-2 py-1 bg-gray-100 rounded text-gray-600">
              👥 成员
            </button>
            <button onClick={() => { setShowAgents(!showAgents); if (!showAgents) { loadAgents(); setShowMembers(false) } }} className="text-xs px-2 py-1 bg-gray-100 rounded text-gray-600">
              🦞 Agents
            </button>
            {myRole === 'owner' && (
              <button onClick={handleDeleteGroup} className="text-xs px-2 py-1 bg-red-100 text-red-600 rounded hover:bg-red-200">
                🗑 删除群
              </button>
            )}
          </div>

          {/* Folder settings popup */}
          {showFolderSettings && (
            <div className="absolute top-12 right-4 z-50 w-80 bg-white rounded-xl shadow-lg border border-gray-200 p-4">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-bold text-gray-800">📁 群内AI可访问的文件夹</h3>
                <button onClick={() => setShowFolderSettings(false)} className="text-gray-400 hover:text-gray-600">✕</button>
              </div>
              <p className="text-xs text-gray-400 mb-3">设置你的隐私文件夹对此群 Agent 的访问权限</p>
              {privateFolders.length === 0 ? (
                <p className="text-sm text-gray-400 text-center py-4">暂无隐私文件夹</p>
              ) : (
                <div className="space-y-2 max-h-60 overflow-y-auto">
                  {privateFolders.map((f: any) => (
                    <div key={f.id} className="flex items-center gap-2 hover:bg-gray-50 rounded-lg px-2 py-1.5">
                      <input type="checkbox" checked={!!allowedFolders[f.id]}
                        onChange={() => toggleFolderAccess(f.id)} className="w-4 h-4 text-primary-500 rounded" />
                      <div className="flex-1 min-w-0">
                        <div className="text-sm text-gray-700 truncate">📁 {f.name}</div>
                        <div className="text-xs text-gray-400">{f.file_count} 个文件</div>
                      </div>
                      {allowedFolders[f.id] && (
                        <select value={allowedFolders[f.id]} onChange={e => setFolderLevel(f.id, e.target.value)}
                          className="text-[10px] border rounded px-1 py-0.5 bg-white text-gray-600">
                          <option value="deep_analyze">深度分析</option>
                          <option value="quote">可引用</option>
                          <option value="read">只读</option>
                        </select>
                      )}
                    </div>
                  ))}
                </div>
              )}
              <div className="mt-3 pt-3 border-t text-xs text-gray-400 flex items-center justify-between">
                <span>{Object.keys(allowedFolders).length > 0 ? `已选 ${Object.keys(allowedFolders).length} 个文件夹` : '未选择，AI仅能访问公开文件夹'}</span>
                <button onClick={saveFolderSettings} className="bg-primary-500 text-white rounded px-3 py-1 text-xs hover:bg-primary-600">💾 保存</button>
              </div>
            </div>
          )}
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-3 space-y-4 bg-gray-50">
          {messages.map((m: any, i: number) => {
            const isMe = m.sender?.id === user?.id
            // Agent messages use [O] (OpenClaw) or [H] (Hermes) prefix to avoid emoji encoding issues
            const isAgent = !m.sender?.id && m.content_type === 'system' && ((m.content || '').startsWith('[O]') || (m.content || '').startsWith('[H]'))
            const _agentNameMatch = isAgent ? (m.content || '').match(/^\[[OH]\]([^:\n]+)/) : null
            const senderName = _agentNameMatch ? _agentNameMatch[1] : (isAgent ? 'Agent' : (m.sender?.nickname || m.sender?.username || ''))
            // Look up agent to determine icon and label
            const agentObj = isAgent ? agents.find((a: any) => a.name === senderName) : null
            const agentIcon = agentObj?.provider_type === 'hermes' ? '🧠' : '🦞'
            const senderInitial = isAgent ? agentIcon : (senderName[0] || '?')
            // personal_agent_id → it's someone's personal agent; otherwise always 群Agent
            const agentLabel = agentObj?.personal_agent_id
              ? (agentObj.created_by === user?.id ? '我的Agent' : '个人Agent')
              : agentObj ? '群Agent' : null
            return (
            <div key={m.id || i} className={`flex gap-2 ${isMe ? 'justify-end' : 'justify-start'}`}>
              {/* Avatar — always on the outer side */}
              {!isMe && (
                <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold flex-shrink-0 ${
                  isAgent ? 'bg-red-100 text-red-500 text-lg' : 'bg-gradient-to-br from-blue-400 to-blue-600 text-white'
                }`}>
                  {isAgent ? agentIcon : senderInitial}
                </div>
              )}

              <div className={`max-w-[70%] ${m.content_type === 'system' && !isAgent ? 'w-full' : ''}`}>
                {/* System messages (non-agent) */}
                {m.content_type === 'system' && !isAgent ? (
                  <div className="text-center text-xs text-gray-400 italic py-2">{m.content}</div>
                ) : (
                  <>
                    {!isMe && (
                      <div className="flex items-center gap-1 mb-0.5 ml-1">
                        <span className="text-xs font-medium text-gray-500">{senderName}</span>
                        {isAgent && agentLabel && (
                          <span className={`text-[10px] px-1 rounded ${
                            agentLabel === '我的Agent' ? 'bg-green-100 text-green-600' :
                            agentLabel === '个人Agent' ? 'bg-orange-100 text-orange-600' :
                            'bg-blue-100 text-blue-600'
                          }`}>
                            {agentLabel}
                          </span>
                        )}
                      </div>
                    )}
                    <div className={`rounded-2xl px-3 py-2 text-sm leading-relaxed ${
                      isMe
                        ? 'bg-primary-500 text-white rounded-br-md'
                        : isAgent
                          ? 'bg-red-50 border border-red-100 text-gray-800 rounded-bl-md'
                          : 'bg-white border border-gray-200 text-gray-800 rounded-bl-md shadow-sm'
                    }`}>
                      {isAgent ? m.content.replace(/^\[[OH]\][^:]*:\s*/, '') : m.content}
                    </div>
                  </>
                )}
              </div>

              {isMe && (
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center text-white text-sm font-bold flex-shrink-0">
                  {(user?.nickname || user?.username || '我')[0]}
                </div>
              )}
            </div>
          )})}
          <div ref={bottomRef} />
        </div>

        <div className="border-t px-4 py-3">
          <div className="flex gap-2">
            <input value={input} onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter') sendMsg() }}
              placeholder={group.openclaw_enabled ? '输入消息，@小投虾 召唤AI' : '输入消息...'}
              className="flex-1 border border-gray-300 rounded-xl px-4 py-2 text-sm outline-none focus:ring-2 focus:ring-primary-500" />
            <button onClick={sendMsg}
              className="bg-primary-500 text-white px-4 py-2 rounded-xl text-sm font-medium hover:bg-primary-600">
              发送
            </button>
          </div>
        </div>
      </div>

      {/* Side panel */}
      {showMembers && (
        <div className="w-60 bg-white rounded-xl shadow-sm p-4 overflow-y-auto">
          <h3 className="font-bold text-sm text-gray-800 mb-3">群成员</h3>
          {group.members?.map((m: any) => (
            <div key={m.user_id} className="flex items-center justify-between py-1.5 border-b border-gray-50 last:border-0">
              <div className="flex items-center gap-2">
                <div className={`w-7 h-7 rounded-full flex items-center justify-center text-white text-xs font-bold flex-shrink-0 ${
                  m.member_type === 'personal_agent' ? 'bg-gradient-to-br from-red-400 to-orange-400 text-sm' : 'bg-gradient-to-br from-blue-400 to-blue-600'
                }`}>
                  {m.member_type === 'personal_agent' ? '🦞' : (m.nickname || m.username || '?')[0]}
                </div>
                <div>
                  <span className="text-sm text-gray-700">
                    {m.member_type === 'personal_agent' ? '🦞 ' : ''}{m.display_name || m.nickname || m.username}
                  </span>
                  <span className="text-xs ml-1">
                    {m.member_type === 'personal_agent' ? (
                      m.user_id?.startsWith(user?.id + '-agent-') ? (
                        <span className="text-[10px] px-1 rounded bg-green-100 text-green-600">我的Agent</span>
                      ) : (
                        <span className="text-[10px] px-1 rounded bg-orange-100 text-orange-600">个人Agent</span>
                      )
                    ) : (m.role !== 'member' ? `[${m.role}]` : '')}
                  </span>
                </div>
              </div>
              {myRole === 'owner' && m.role !== 'owner' && (
                <button onClick={() => setMemberRole(group.id, m.user_id, m.role === 'admin' ? 'member' : 'admin')}
                  className="text-xs text-gray-400 hover:text-primary-500">{m.role === 'admin' ? '降级' : '升管理'}</button>
              )}
              {myRole !== 'member' && m.role !== 'owner' && m.user_id !== user?.id && (
                <button onClick={() => { kickMember(group.id, m.user_id); getGroup(group.id).then((d) => setGroup(d.group)) }}
                  className="text-xs text-red-400 hover:text-red-500">移除</button>
              )}
            </div>
          ))}
          {/* Invite buttons */}
          <div className="mt-3 border-t pt-2 space-y-1">
            {group.group_type !== 'agent_room' && (
              <button onClick={() => { getFriends().then((d) => { setFriends(d.items); setShowInvite(true) }) }}
                className="w-full text-left text-sm text-primary-500 hover:text-primary-600 px-1">
                👤 + 邀请好友
              </button>
            )}
            {/* Always show invite agent option */}
            <button onClick={async () => {
              const { data } = await client.get('/agents/personal')
              const agentItems = (data.items || []).map((a: any) => ({ friend_id: a.id, nickname: '🦞 ' + a.name, title: a.persona || 'Agent', _isAgent: true }))
              setFriends(agentItems)
              setShowInvite(true)
            }} className="w-full text-left text-sm text-purple-500 hover:text-purple-600 px-1">
              🦞 + 邀请 Agent
            </button>
          </div>
          {showInvite && (
            <div className="mt-2 max-h-40 overflow-y-auto border-t pt-2">
              {friends.map((f: any) => (
                <button key={f.friend_id} onClick={() => handleInvite(f.friend_id)}
                  className="block w-full text-left px-2 py-1 text-sm hover:bg-gray-50 rounded">
                  {f.nickname || f.username}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Agents panel */}
      {showAgents && (
        <div className="w-60 bg-white rounded-xl shadow-sm p-4 overflow-y-auto">
          <h3 className="font-bold text-sm text-gray-800 mb-3">🦞 群内 AI Agents</h3>
          {agents.map((a: any) => (
            <div key={a.id} className="py-2 border-b border-gray-50 last:border-0">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span className="text-lg">{a.provider_type === 'hermes' ? '🧠' : '🦞'}</span>
                  <span className="text-sm font-medium text-gray-700">{a.name}</span>
                  {a.personal_agent_id
                    ? (a.created_by === user?.id
                      ? <span className="text-[10px] px-1 rounded bg-green-100 text-green-600">我的Agent</span>
                      : <span className="text-[10px] px-1 rounded bg-orange-100 text-orange-600">个人Agent</span>)
                    : <span className="text-[10px] px-1 rounded bg-blue-100 text-blue-600">群Agent</span>
                  }
                  {a.visibility === 'private' && <span className="text-[10px] bg-yellow-100 text-yellow-700 px-1 rounded">仅自己</span>}
                  <span className="text-[10px] text-gray-400">by {a.created_by_name || '?'}</span>
                </div>
                <div className="flex items-center gap-1">
                  {(myRole === 'owner' || a.created_by === user?.id) && (
                    <button onClick={() => openAgentSettings(a)}
                      className="text-[10px] px-2 py-1 bg-gray-100 rounded text-gray-600 hover:bg-gray-200">
                      ⚙️ 设置
                    </button>
                  )}
                  {(myRole === 'owner' || a.created_by === user?.id) && (
                    <button onClick={() => deleteAgent(a.id)} className="text-xs text-red-400 hover:text-red-500">🗑</button>
                  )}
                </div>
              </div>
              {/* Permission badges (read-only) */}
              <div className="flex gap-1 mt-0.5 flex-wrap">
                {[
                  { key: 'can_analyze', label: '分析' },
                  { key: 'can_search', label: '搜索' },
                  { key: 'can_kick', label: '踢人' },
                  { key: 'can_invite', label: '邀请' },
                ].map(p => (
                  <span key={p.key} className={`text-[10px] px-1 py-0.5 rounded-full ${
                    a[p.key] ? 'bg-primary-50 text-primary-600' : 'bg-gray-50 text-gray-300'
                  }`}>
                    {a[p.key] ? '✓' : '○'} {p.label}
                  </span>
                ))}
              </div>
            </div>
          ))}
          <div className="mt-3 pt-3 border-t">
            <input value={newAgentName} onChange={e => setNewAgentName(e.target.value)}
              placeholder="Agent名称" className="w-full border rounded px-2 py-1 text-sm mb-2 outline-none" />
            <input value={newAgentPrompt} onChange={e => setNewAgentPrompt(e.target.value)}
              placeholder="系统提示词（可选）" className="w-full border rounded px-2 py-1 text-sm mb-2 outline-none" />
            <select value={newAgentProvider} onChange={e => setNewAgentProvider(e.target.value)}
              className="w-full border rounded px-2 py-1 text-sm mb-2 outline-none bg-white">
              <option value="openclaw">🦞 OpenClaw</option>
              <option value="hermes">🧠 Hermes</option>
            </select>
            <select value={newAgentLLM} onChange={e => setNewAgentLLM(e.target.value)}
              className="w-full border rounded px-2 py-1 text-sm mb-2 outline-none bg-white">
              <option value="">🔮 LLM API（默认）</option>
              {llmRegistry.map((r: any) => (
                <option key={r.id} value={r.id}>{r.icon} {r.name}</option>
              ))}
            </select>
            <label className="flex items-center gap-1 text-xs text-gray-500 mb-2">
              <input type="checkbox" defaultChecked={false}
                onChange={e => setNewAgentPvt(e.target.checked ? 'private' : 'public')} />
              仅自己可用
            </label>
            <button onClick={createAgent} className="w-full bg-primary-500 text-white rounded px-3 py-1 text-sm">
              创建 Agent
            </button>
          </div>
        </div>
      )}

      {/* Agent settings modal */}
      {agentSettings && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30" onClick={() => setAgentSettings(null)}>
          <div className="bg-white rounded-2xl shadow-2xl p-6 w-96 max-h-[80vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-lg">🦞 {agentSettings.name} 设置</h3>
              <button onClick={() => setAgentSettings(null)} className="text-gray-400 hover:text-gray-600 text-lg">✕</button>
            </div>

            {/* Avatar */}
            <div className="mb-4 flex items-center gap-3">
              <div className="w-14 h-14 rounded-full bg-gradient-to-br from-red-400 to-orange-400 flex items-center justify-center text-white font-bold text-2xl">
                🦞
              </div>
              <label className="text-sm text-primary-500 cursor-pointer hover:text-primary-600">
                📷 更换头像
                <input type="file" accept="image/*" className="hidden" onChange={async (e) => {
                  const file = e.target.files?.[0]; if (!file) return
                  const form = new FormData(); form.append('file', file)
                  await client.post(`/groups/${group!.id}/agents/${agentSettings.id}/avatar`, form, { headers: { 'Content-Type': 'multipart/form-data' } })
                  loadAgents(); setAgentSettings(null)
                }} />
              </label>
            </div>

            {/* LLM API */}
            <div className="mb-4">
              <h4 className="text-sm font-bold text-gray-600 mb-2">🔮 LLM API</h4>
              <select value={agentSettings.llm_id || ''}
                onChange={e => {
                  const v = e.target.value
                  setAgentSettings({ ...agentSettings, llm_id: v })
                  client.put(`/groups/${group!.id}/agents/${agentSettings.id}`, { llm_id: v }).catch(() => {})
                }}
                className="w-full border rounded px-3 py-2 text-sm outline-none bg-white">
                <option value="">默认（DeepSeek）</option>
                {llmRegistry.map((r: any) => (
                  <option key={r.id} value={r.id}>{r.icon} {r.name}</option>
                ))}
              </select>
            </div>

            {/* Permission toggles */}
            <div className="mb-4">
              <h4 className="text-sm font-bold text-gray-600 mb-2">权限</h4>
              <div className="grid grid-cols-2 gap-2">
                {[
                  { key: 'can_analyze', label: '分析' },
                  { key: 'can_search', label: '搜索' },
                  { key: 'can_kick', label: '踢人' },
                  { key: 'can_invite', label: '邀请' },
                ].map(p => (
                  <label key={p.key} className="flex items-center gap-2 text-sm cursor-pointer hover:bg-gray-50 rounded px-2 py-1.5">
                    <input type="checkbox" checked={!!agentSettings[p.key]}
                      onChange={async () => {
                        await client.put(`/groups/${group!.id}/agents/${agentSettings.id}`, { [p.key]: agentSettings[p.key] ? 0 : 1 })
                        setAgentSettings({...agentSettings, [p.key]: !agentSettings[p.key]})
                      }}
                      className="w-4 h-4 text-primary-500 rounded" />
                    {p.label}
                  </label>
                ))}
              </div>
            </div>

            {/* Skills */}
            <div className="mb-4">
              <h4 className="text-sm font-bold text-gray-600 mb-2">🧩 技能</h4>
              {allSkills.length === 0 ? (
                <p className="text-xs text-gray-400">暂无可用 Skill，先去 Skills 商店安装或上传</p>
              ) : (
                <div className="space-y-1 max-h-48 overflow-y-auto">
                  {allSkills.map((s: any) => (
                    <label key={s.skill_id} className="flex items-center gap-2 text-sm cursor-pointer hover:bg-gray-50 rounded px-2 py-1.5">
                      <input type="checkbox" checked={agentSkillSet.has(s.skill_id)}
                        onChange={() => {
                          const next = new Set(agentSkillSet)
                          if (next.has(s.skill_id)) next.delete(s.skill_id)
                          else next.add(s.skill_id)
                          setAgentSkillSet(next)
                        }}
                        className="w-4 h-4 text-primary-500 rounded" />
                      <span>{s.icon} {s.name}</span>
                    </label>
                  ))}
                </div>
              )}
            </div>

            <button onClick={saveAgentSettings}
              className="w-full bg-primary-500 text-white rounded-lg py-2.5 text-sm font-medium hover:bg-primary-600">
              保存设置
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

// Polyfill location for WebSocket URL
const location = typeof window !== 'undefined' ? window.location : { protocol: 'http:', host: 'localhost:5173' }
