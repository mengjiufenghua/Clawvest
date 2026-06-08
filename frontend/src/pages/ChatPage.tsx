import { useState, useRef, useEffect } from 'react'
import { useAuthStore } from '../store/authStore'
import { useChat } from '../hooks/useChat'
import { listSpaceFiles, uploadSpaceFile } from '../api/space'
import client from '../api/client'

export default function ChatPage() {
  const user = useAuthStore((s) => s.user)
  const [agents, setAgents] = useState<any[]>([])
  const [activeAgent, setActiveAgent] = useState<any>(() => {
    const saved = sessionStorage.getItem('active_personal_agent')
    return saved ? JSON.parse(saved) : null
  })
  const { messages, send, loading, historyLoaded } = useChat('openclaw', activeAgent?.id || '')
  const [input, setInput] = useState('')
  const [uploading, setUploading] = useState(false)
  const [showSpaceFiles, setShowSpaceFiles] = useState(false)
  const [spaceFiles, setSpaceFiles] = useState<any[]>([])
  const [showFolderSettings, setShowFolderSettings] = useState(false)
  const [privateFolders, setPrivateFolders] = useState<any[]>([])
  const [showAgentCreate, setShowAgentCreate] = useState(false)
  const [newAgentName, setNewAgentName] = useState('')
  const [newAgentPersona, setNewAgentPersona] = useState('')
  const [newAgentProvider, setNewAgentProvider] = useState('openclaw')
  const [newAgentEndpoint, setNewAgentEndpoint] = useState('')
  const [newAgentApiKey, setNewAgentApiKey] = useState('')
  const [newAgentModel, setNewAgentModel] = useState('')
  const [llmRegistry, setLlmRegistry] = useState<any[]>([])
  const [newLLMId, setNewLLMId] = useState('')
  const [otaMode, setOtaMode] = useState(false)
  const [useCustomLLM, setUseCustomLLM] = useState(false)
  const [newLLMUrl, setNewLLMUrl] = useState('')
  const [newLLMKey, setNewLLMKey] = useState('')
  const [newLLMModel, setNewLLMModel] = useState('')

  // Fetch LLM registry
  useEffect(() => {
    client.get('/agents/personal/llm-registry').then(({ data }) => setLlmRegistry(data.items || [])).catch(() => {})
  }, [])
  const [showSkillSettings, setShowSkillSettings] = useState(false)
  const [installedSkills, setInstalledSkills] = useState<any[]>([])
  const [agentSkills, setAgentSkills] = useState<Set<string>>(new Set())
  const [allowedFolders, setAllowedFolders] = useState<Record<string, string>>({})  // folder_id -> level
  const fileRef = useRef<HTMLInputElement>(null)
  const skillFileRef = useRef<HTMLInputElement>(null)
  const bottomRef = useRef<HTMLDivElement>(null)
  const spaceRef = useRef<HTMLDivElement>(null)

  // Load personal agents
  useEffect(() => {
    client.get('/agents/personal').then(({ data }) => {
      const list = data.items || []
      setAgents(list)
      if (!activeAgent && list.length > 0) {
        setActiveAgent(list[0])
        sessionStorage.setItem('active_personal_agent', JSON.stringify(list[0]))
      }
    }).catch(() => {})
  }, [])

  const selectAgent = (a: any) => {
    setActiveAgent(a)
    sessionStorage.setItem('active_personal_agent', JSON.stringify(a))
    // Force reload to reset chat session for this agent
    window.location.reload()
  }

  const generateDefaultName = () => {
    const nums = agents.map(a => {
      const m = a.name.match(/小投虾(\d+)号/)
      return m ? parseInt(m[1]) : 0
    })
    let next = 1
    while (nums.includes(next)) next++
    return `小投虾${next}号`
  }

  const handleCreateAgent = async () => {
    const agentName = newAgentName.trim() || generateDefaultName()
    if (agents.find(a => a.name === agentName)) { alert('已存在同名Agent'); return }
    const needsConfig = newAgentProvider !== 'openclaw' && newAgentProvider !== 'hermes'
    const config = needsConfig
      ? JSON.stringify({ endpoint: newAgentEndpoint, api_key: newAgentApiKey, model: newAgentModel || 'hermes' })
      : '{}'
    const { data } = await client.post('/agents/personal', {
      name: agentName, persona: newAgentPersona, avatar: '🦞',
      provider_type: newAgentProvider, provider_config: config,
      llm_id: useCustomLLM ? '__custom__' : newLLMId,
      llm_base_url: useCustomLLM ? newLLMUrl : '',
      llm_api_key: useCustomLLM ? newLLMKey : '',
      llm_model: useCustomLLM ? newLLMModel : '',
    })
    setAgents(prev => [...prev, data.agent])
    sessionStorage.setItem('active_personal_agent', JSON.stringify(data.agent))
    setNewAgentName(''); setNewAgentPersona(''); setNewAgentProvider('openclaw')
    setNewAgentEndpoint(''); setNewAgentApiKey(''); setNewAgentModel('')
    setUseCustomLLM(false); setNewLLMUrl(''); setNewLLMKey(''); setNewLLMModel('')
    setShowAgentCreate(false)
    window.location.reload()
  }

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      // Upload to space — auto-deduplicates filename, same path for chat reference
      const data = await uploadSpaceFile(file)
      await send(`上传了BP文件: ${data.filename}`, { file_id: data.file_path, filename: data.filename })
    } catch (err: any) {
      setMessages(prev => [...prev, { role: 'assistant', text: `❌ ${err.response?.data?.detail || '上传失败，请重试'}` }])
    } finally {
      setUploading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  async function apiPost(url: string, file: File) {
    const form = new FormData()
    form.append('file', file)
    await (await import('../api/client')).default.post(url, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  }

  const handleSpacePick = async () => {
    if (showSpaceFiles) { setShowSpaceFiles(false); return }
    try {
      const data = await listSpaceFiles(1)
      setSpaceFiles(data.items || [])
    } catch { setSpaceFiles([]) }
    setShowSpaceFiles(true)
    setTimeout(() => {
      const handler = (e: MouseEvent) => {
        if (spaceRef.current && !spaceRef.current.contains(e.target as Node)) {
          setShowSpaceFiles(false)
          document.removeEventListener('mousedown', handler)
        }
      }
      document.addEventListener('mousedown', handler)
    }, 100)
  }

  const handleSpaceFileSelect = async (f: any) => {
    setShowSpaceFiles(false)
    await send(f.filename, { file_id: f.file_path, filename: f.filename })
  }

  const loadFolderSettings = async () => {
    try {
      const [foldersRes, settingsRes] = await Promise.all([
        client.get('/space/folders'),
        client.get('/chat/settings'),
      ])
      const privateOnly = (foldersRes.data.items || []).filter((f: any) => !f.is_public)
      setPrivateFolders(privateOnly)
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
    try { await client.put('/chat/settings', { allowed_folders: allowedFolders }) } catch {}
    setShowFolderSettings(false)
  }

  const handleOpenFolderSettings = () => {
    setShowFolderSettings(!showFolderSettings)
    if (!showFolderSettings) loadFolderSettings()
  }

  const loadSkillSettings = async () => {
    if (!activeAgent) return
    try {
      const [skillRes, agentRes] = await Promise.all([
        client.get('/skills/installed'),
        client.get(`/agents/personal/${activeAgent.id}/skills`),
      ])
      // Filter: only show enabled skills usable by personal agents
      const all = (skillRes.data.items || []).filter((s: any) => s.enabled && s.scope !== 'group')
      setInstalledSkills(all)
      setAgentSkills(new Set(agentRes.data.enabled_skills || []))
    } catch {}
  }

  const toggleSkill = async (skillId: string) => {
    if (!activeAgent) return
    const next = new Set(agentSkills)
    if (next.has(skillId)) next.delete(skillId)
    else next.add(skillId)
    setAgentSkills(next)
    await client.put(`/agents/personal/${activeAgent.id}/skills`, { enabled_skills: [...next] })
  }

  const handleSkillUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.name.endsWith('.py')) { alert('只支持 .py 文件'); return }
    const form = new FormData()
    form.append('file', file)
    try {
      await client.post('/skills/upload?name=' + encodeURIComponent(file.name.replace('.py','')) + '&scope=personal&category=custom', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      loadSkillSettings()
      alert('Skill 上传成功！重启后端后生效')
    } catch (err: any) {
      alert(err.response?.data?.detail || '上传失败')
    }
    if (skillFileRef.current) skillFileRef.current.value = ''
  }

  const handleChangeLLM = async (agentId: string, llmId: string, customUrl?: string, customKey?: string, customModel?: string) => {
    const body: any = { llm_id: llmId }
    if (llmId === '__custom__') {
      body.llm_base_url = customUrl || ''
      body.llm_api_key = customKey || ''
      body.llm_model = customModel || ''
    }
    // Optimistic update first — prevent flash
    setAgents(prev => prev.map(a => a.id === agentId ? { ...a, llm_id: llmId } : a))
    if (activeAgent?.id === agentId) {
      setActiveAgent(prev => ({ ...prev, llm_id: llmId }))
    }
    try {
      await client.put(`/agents/personal/${agentId}`, body)
    } catch (err: any) {
      // Revert on failure
      setAgents(prev => prev.map(a => a.id === agentId ? { ...a, llm_id: a.llm_id } : a))
    }
  }

  const handleOpenSkillSettings = () => {
    setShowSkillSettings(!showSkillSettings)
    if (!showSkillSettings) loadSkillSettings()
  }

  const handleSend = async () => {
    const text = input.trim()
    if (!text || loading) return
    setInput('')
    await send(text)
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend() }
  }

  const hasMessages = messages.length > 0

  // Agent list view (when no agent selected)
  if (!activeAgent) {
    return (
      <div>
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-2xl font-bold text-gray-800">🦞 我的 Agent</h2>
          <button onClick={() => setShowAgentCreate(!showAgentCreate)}
            className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600">
            + 创建 Agent
          </button>
        </div>

        {showAgentCreate && (
          <div className="bg-white rounded-xl p-5 shadow-sm border mb-6">
            <input value={newAgentName} onChange={e => setNewAgentName(e.target.value)}
              placeholder={`名称（默认: ${generateDefaultName()}）`}
              className="w-full border rounded-lg px-3 py-2 text-sm mb-3 outline-none" />
            <input value={newAgentPersona} onChange={e => setNewAgentPersona(e.target.value)}
              placeholder="人格描述（如：你是一位资深投资分析师...）"
              className="w-full border rounded-lg px-3 py-2 text-sm mb-3 outline-none" />
            <select value={newAgentProvider} onChange={e => setNewAgentProvider(e.target.value)}
              className="w-full border rounded-lg px-3 py-2 text-sm mb-3 outline-none bg-white">
              <option value="openclaw">🦞 OpenClaw（默认）</option>
              <option value="hermes">🧠 Hermes Agent（本地引擎）</option>
              <option value="openai_compatible">🔗 OpenAI 兼容 API</option>
              <option value="custom">🏠 自定义端点</option>
            </select>
            <select value={useCustomLLM ? '__custom__' : newLLMId}
              onChange={e => {
                const v = e.target.value
                if (v === '__custom__') { setUseCustomLLM(true); setNewLLMId('') }
                else { setUseCustomLLM(false); setNewLLMId(v) }
              }}
              className="w-full border rounded-lg px-3 py-2 text-sm mb-3 outline-none bg-white">
              <option value="">🔮 LLM API（默认：DeepSeek）</option>
              {llmRegistry.map((r: any) => (
                <option key={r.id} value={r.id}>{r.icon} {r.name}</option>
              ))}
              <option value="__custom__">⚙️ 自定义 API...</option>
            </select>
            {useCustomLLM && (
              <div className="space-y-2 mb-3 p-3 bg-blue-50 rounded-lg">
                <input value={newLLMUrl} onChange={e => setNewLLMUrl(e.target.value)}
                  placeholder="LLM API 地址（如 https://api.openai.com/v1）"
                  className="w-full border rounded px-2 py-1.5 text-sm outline-none" />
                <input value={newLLMKey} onChange={e => setNewLLMKey(e.target.value)}
                  placeholder="LLM API Key"
                  className="w-full border rounded px-2 py-1.5 text-sm outline-none" />
                <input value={newLLMModel} onChange={e => setNewLLMModel(e.target.value)}
                  placeholder="模型名（如 gpt-4）"
                  className="w-full border rounded px-2 py-1.5 text-sm outline-none" />
              </div>
            )}
            {(newAgentProvider === 'openai_compatible' || newAgentProvider === 'custom') && (
              <div className="space-y-2 mb-3 p-3 bg-gray-50 rounded-lg">
                <input value={newAgentEndpoint} onChange={e => setNewAgentEndpoint(e.target.value)}
                  placeholder="API 地址（如  http://localhost:8080/v1）"
                  className="w-full border rounded px-2 py-1.5 text-sm outline-none" />
                <input value={newAgentApiKey} onChange={e => setNewAgentApiKey(e.target.value)}
                  placeholder="API Key（可选）"
                  className="w-full border rounded px-2 py-1.5 text-sm outline-none" />
                <input value={newAgentModel} onChange={e => setNewAgentModel(e.target.value)}
                  placeholder="模型名（如 hermes / gpt-4，可选）"
                  className="w-full border rounded px-2 py-1.5 text-sm outline-none" />
              </div>
            )}
            <div className="flex gap-2">
              <button onClick={handleCreateAgent} className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm">创建</button>
              <button onClick={() => setShowAgentCreate(false)} className="bg-gray-100 px-4 py-2 rounded-lg text-sm">取消</button>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {agents.map(a => (
            <div key={a.id} onClick={() => selectAgent(a)}
              className="bg-white rounded-xl p-5 shadow-sm border border-gray-100 hover:shadow-md hover:border-primary-200 transition-all cursor-pointer group relative">
              <div className="flex items-center gap-3 mb-3">
                <div className="w-12 h-12 rounded-full bg-gradient-to-br from-red-400 to-orange-400 flex items-center justify-center text-white font-bold text-2xl">
                  🦞
                </div>
                <div className="flex-1">
                  <h3 className="font-bold text-gray-800">{a.name}
                    <span className={`ml-1 text-[10px] px-1 rounded ${
                      (a.provider_type || 'openclaw') === 'hermes' ? 'bg-purple-100 text-purple-600' :
                      (a.provider_type || 'openclaw') !== 'openclaw' ? 'bg-amber-100 text-amber-600' :
                      'bg-gray-100 text-gray-500'
                    }`}>
                      {(a.provider_type || 'openclaw') === 'hermes' ? 'Hermes' :
                       (a.provider_type || 'openclaw') === 'openclaw' ? 'OpenClaw' : a.provider_type}
                    </span>
                  </h3>
                  <p className="text-xs text-gray-400">{a.lifecycle === 'active' ? '🟢 在线' : a.lifecycle}</p>
                  {/* LLM API selector */}
                  <select value={a.llm_id || ''} onChange={e => {
                    e.stopPropagation()
                    const v = e.target.value
                    if (v === '__custom__') {
                      const url = prompt('LLM API 地址（如 https://api.openai.com/v1）:', a.llm_base_url || '')
                      if (url === null) return
                      const key = prompt('API Key:', a.llm_api_key || '')
                      if (key === null) return
                      const model = prompt('模型名（如 gpt-4）:', a.llm_model || '')
                      if (model === null) return
                      handleChangeLLM(a.id, '__custom__', url, key, model)
                    } else {
                      handleChangeLLM(a.id, v)
                    }
                  }}
                    onClick={e => e.stopPropagation()}
                    className="mt-2 w-full text-[10px] border rounded px-1 py-0.5 outline-none bg-gray-50 text-gray-500">
                    <option value="">🔮 LLM: 默认</option>
                    {llmRegistry.map((r: any) => (
                      <option key={r.id} value={r.id}>{r.icon} {r.name}</option>
                    ))}
                    <option value="__custom__">{a.llm_id === '__custom__' ? '⚙️ '+ (a.llm_model || '自定义') : '⚙️ 自定义...'}</option>
                  </select>
                </div>
              </div>
              {a.persona && <p className="text-sm text-gray-500 line-clamp-2">{a.persona}</p>}
              <button onClick={e => { e.stopPropagation(); client.delete(`/agents/personal/${a.id}`).then(() => { setAgents(prev => prev.filter(x => x.id !== a.id)); sessionStorage.removeItem(`chat_session_${a.id}`) }) }}
                className="absolute top-3 right-3 text-gray-300 hover:text-red-500 opacity-0 group-hover:opacity-100 text-sm">
                🗑
              </button>
            </div>
          ))}
          {agents.length === 0 && !showAgentCreate && (
            <div className="col-span-full text-center py-16">
              <div className="text-5xl mb-4">🦞</div>
              <p className="text-gray-500">还没有创建 Agent</p>
              <button onClick={() => setShowAgentCreate(true)}
                className="mt-4 bg-primary-500 text-white px-4 py-2 rounded-lg text-sm">创建第一个 Agent</button>
            </div>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-[calc(100vh-100px)] bg-white rounded-xl shadow-sm overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-primary-500 to-orange-400 px-6 py-4 text-white relative">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={() => { setActiveAgent(null); sessionStorage.removeItem('active_personal_agent') }}
              className="text-white/70 hover:text-white text-lg mr-1">←</button>
            <span className="text-3xl">🦞</span>
            <div>
              <h2 className="font-bold text-lg">{activeAgent?.name || '小投虾'}</h2>
              <p className="text-sm opacity-90">{activeAgent?.persona ? activeAgent.persona.slice(0, 30) : 'AI 创投助手'}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={handleOpenSkillSettings}
              className="text-white/80 hover:text-white text-lg transition-colors relative"
              title="Agent 技能配置">
              🧩
            </button>
            <button onClick={handleOpenFolderSettings}
              className="text-white/80 hover:text-white text-lg transition-colors relative"
              title="文件夹访问设置">
              ⚙️
            </button>
            <select value={activeAgent?.llm_id || ''}
              onChange={e => handleChangeLLM(activeAgent?.id || '', e.target.value)}
              className="text-xs bg-white/10 text-white/80 border border-white/20 rounded px-2 py-1 outline-none cursor-pointer">
              <option value="">🔮 默认</option>
              {llmRegistry.map((r: any) => (
                <option key={r.id} value={r.id}>{r.icon} {r.name}</option>
              ))}
              <option value="__custom__">⚙️ 自定义...</option>
            </select>
            {activeAgent?.llm_id === '__custom__' && (
              <span className="text-[10px] text-white/50">(在 Agent 列表中编辑)</span>
            )}
          </div>
        </div>

        {/* Folder settings popup */}
        {showFolderSettings && (
          <div className="absolute top-14 right-4 z-50 w-72 bg-white rounded-xl shadow-lg border border-gray-200 p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-gray-800">📁 AI 可访问的文件夹</h3>
              <button onClick={() => setShowFolderSettings(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>
            <p className="text-xs text-gray-400 mb-3">公开文件夹自动可访问，此处控制隐私文件夹</p>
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
                      <select value={allowedFolders[f.id]}
                        onChange={e => setFolderLevel(f.id, e.target.value)}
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
            <div className="mt-3 pt-3 border-t text-xs text-gray-400">
              {Object.keys(allowedFolders).length > 0
                ? `已选 ${Object.keys(allowedFolders).length} 个文件夹`
                : '未选择任何文件夹，AI 仅能访问公开文件夹'}
            </div>
            <button onClick={saveFolderSettings}
              className="mt-2 w-full bg-primary-500 text-white rounded-lg py-1.5 text-xs font-medium hover:bg-primary-600">
              💾 保存设置
            </button>
          </div>
        )}

        {/* Skills settings popup */}
        {showSkillSettings && (
          <div className="absolute top-14 right-4 z-50 w-72 bg-white rounded-xl shadow-lg border border-gray-200 p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-gray-800">🧩 Agent 技能</h3>
              <button onClick={() => setShowSkillSettings(false)} className="text-gray-400 hover:text-gray-600">✕</button>
            </div>
            <p className="text-xs text-gray-400 mb-3">启用后 Agent 可调用对应 Skill</p>
            {installedSkills.length === 0 ? (
              <p className="text-sm text-gray-400 text-center py-4">暂无可用 Skill，先去 Skills 商店安装</p>
            ) : (
              <div className="space-y-2 max-h-60 overflow-y-auto">
                {installedSkills.map((s: any) => (
                  <label key={s.skill_id} className="flex items-center gap-2 cursor-pointer hover:bg-gray-50 rounded-lg px-2 py-1.5">
                    <input type="checkbox" checked={agentSkills.has(s.skill_id)}
                      onChange={() => toggleSkill(s.skill_id)}
                      className="w-4 h-4 text-primary-500 rounded" />
                    <div className="flex-1 min-w-0">
                      <div className="text-sm text-gray-700 truncate">{s.icon} {s.name}
                      {s.scope === 'personal' && <span className="ml-1 text-[10px] bg-purple-100 text-purple-600 px-1 rounded">个人</span>}
                    </div>
                    <div className="text-xs text-gray-400">{s.category}{s.scope === 'group' ? ' · 仅群Agent' : s.scope === 'personal' ? ' · 仅个人Agent' : ''}</div>
                    </div>
                  </label>
                ))}
              </div>
            )}
            <div className="mt-3 pt-3 border-t text-xs">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={otaMode}
                  onChange={async e => {
                    setOtaMode(e.target.checked)
                    if (activeAgent) {
                      await client.put(`/agents/personal/${activeAgent.id}`, { llm_id: e.target.checked ? '__ota__' : '' })
                      if (e.target.checked) {
                        // Enable the LLM router skill
                        const next = new Set(agentSkills)
                        next.add('llm_router')
                        setAgentSkills(next)
                        await client.put(`/agents/personal/${activeAgent.id}/skills`, { enabled_skills: [...next] })
                      }
                    }
                  }}
                  className="w-4 h-4 text-primary-500 rounded" />
                <span className="text-gray-600">🤖 OTA 自主选模型</span>
              </label>
              {otaMode && <p className="text-gray-400 mt-1 text-[10px]">Agent 会根据任务自动选择最合适的 LLM</p>}
            </div>
            <div className="mt-2 pt-2 border-t text-xs text-gray-400">
              {agentSkills.size > 0 ? `已启用 ${agentSkills.size} 个技能` : '未启用任何技能'}
            </div>
            {/* Upload custom skill */}
            <div className="mt-2 pt-2 border-t">
              <input ref={skillFileRef} type="file" accept=".py" onChange={handleSkillUpload} className="hidden" />
              <button onClick={() => skillFileRef.current?.click()}
                className="w-full text-xs text-purple-500 hover:text-purple-600 py-1">
                📤 上传自定义 Skill
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4 bg-gray-50">
        {!historyLoaded ? (
          <div className="text-center py-16 text-gray-400">加载中...</div>
        ) : !hasMessages ? (
          <div className="text-center py-16 text-gray-400">
            <div className="text-5xl mb-4">🦞</div>
            <p className="text-lg font-medium mb-2">你好！我是{activeAgent?.name || '小投虾助手'}</p>
            <div className="text-sm space-y-1">
              <p>🔍 「找深圳硬科技天使轮项目」—— 自然语言搜项目</p>
              <p>📤 「提交项目」或上传BP —— 对话式发布项目</p>
              <p>💬 多轮筛选：先说「找深圳项目」，再追加「天使轮的」</p>
            </div>
          </div>
        ) : (
          messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[75%]`}>
                {msg.role === 'assistant' && (
                  <span className="text-xs text-gray-400 ml-1 mb-1 block">
                    {activeAgent?.provider_type === 'hermes' ? '🧠' : '🦞'} {activeAgent?.name || '小投虾'}
                    <span className="ml-1 text-[10px] px-1 rounded bg-green-100 text-green-600">我的Agent</span>
                    <span className={`ml-1 text-[10px] px-1 rounded ${
                      activeAgent?.provider_type === 'hermes' ? 'bg-purple-100 text-purple-600' :
                      activeAgent?.provider_type === 'openai_compatible' ? 'bg-cyan-100 text-cyan-600' :
                      activeAgent?.provider_type === 'custom' ? 'bg-amber-100 text-amber-600' :
                      'bg-gray-100 text-gray-500'
                    }`}>
                      {activeAgent?.provider_type === 'hermes' ? 'Hermes' :
                       activeAgent?.provider_type === 'openai_compatible' ? '外部API' :
                       activeAgent?.provider_type === 'custom' ? '本地' : 'OpenClaw'}
                    </span>
                  </span>
                )}
                <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                  msg.role === 'user'
                    ? 'bg-primary-500 text-white rounded-br-md'
                    : 'bg-white border border-gray-200 text-gray-800 rounded-bl-md shadow-sm'
                }`}>
                  {msg.text}
                </div>

                {msg.type === 'project_cards' && msg.cards && msg.cards.length > 0 && (
                  <div className="mt-3 space-y-2">
                    {msg.cards.map((card: any) => (
                      <a
                        key={card.id}
                        href={`/project/${card.id}`}
                        className="block bg-white border border-gray-200 rounded-lg p-3 hover:border-primary-300 hover:shadow-sm transition-all"
                      >
                        <div className="font-medium text-gray-800">{card.name}</div>
                        <div className="text-xs text-gray-500 mt-0.5 line-clamp-1">{card.tagline}</div>
                        <div className="flex gap-1.5 mt-2">
                          <span className="px-1.5 py-0.5 bg-blue-50 text-blue-600 rounded text-xs">{card.industry}</span>
                          <span className="px-1.5 py-0.5 bg-green-50 text-green-600 rounded text-xs">{card.region}</span>
                          <span className="px-1.5 py-0.5 bg-orange-50 text-orange-600 rounded text-xs">{card.stage}</span>
                          {card.amount > 0 && (
                            <span className="px-1.5 py-0.5 bg-gray-100 text-gray-600 rounded text-xs">{card.amount}万</span>
                          )}
                        </div>
                      </a>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))
        )}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-2xl px-4 py-2 text-sm text-gray-500 animate-pulse">
              小投虾正在思考...
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="border-t border-gray-200 px-4 py-3 bg-white">
        <div className="flex gap-2">
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.ppt,.pptx"
            onChange={handleFileUpload}
            className="hidden"
          />
          <button
            onClick={() => fileRef.current?.click()}
            disabled={loading || uploading}
            className="text-gray-400 hover:text-primary-500 px-2 py-2.5 text-lg transition-colors disabled:opacity-50"
            title="上传新文件"
          >
            {uploading ? '⏳' : '📎'}
          </button>
          <div className="relative" ref={spaceRef}>
            <button
              onClick={handleSpacePick}
              disabled={loading || uploading}
              className={`px-2 py-2.5 text-lg transition-colors disabled:opacity-50 ${
                showSpaceFiles ? 'text-primary-500' : 'text-gray-400 hover:text-primary-500'
              }`}
              title="从空间选择文件"
            >
              📁
            </button>
            {showSpaceFiles && (
              <div className="absolute bottom-full left-0 mb-2 w-72 bg-white border border-gray-200 rounded-xl shadow-lg z-50 max-h-60 overflow-y-auto">
                <div className="px-3 py-2 text-xs text-gray-400 font-medium border-b">从空间选择文件</div>
                {spaceFiles.length === 0 ? (
                  <div className="px-3 py-4 text-sm text-gray-400 text-center">
                    空间还是空的，去「我的空间」上传文件
                  </div>
                ) : (
                  spaceFiles.map((f: any) => (
                    <button
                      key={f.id}
                      onClick={() => handleSpaceFileSelect(f)}
                      className="w-full text-left px-3 py-2.5 hover:bg-gray-50 flex items-center gap-2 text-sm border-b border-gray-50 last:border-0"
                    >
                      <span className="text-lg">{f.file_type?.includes('pdf') ? '📄' : '📎'}</span>
                      <div className="flex-1 min-w-0">
                        <div className="text-gray-700 truncate">{f.filename}</div>
                        <div className="text-xs text-gray-400">{f.created_at?.slice(0, 10)}</div>
                      </div>
                    </button>
                  ))
                )}
              </div>
            )}
          </div>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="找项目、分析用户、上传BP..."
            className="flex-1 border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 focus:border-transparent outline-none"
            disabled={loading}
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="bg-primary-500 text-white px-5 py-2.5 rounded-xl text-sm font-medium hover:bg-primary-600 disabled:opacity-50 transition-colors"
          >
            发送
          </button>
        </div>
      </div>
    </div>
  )
}
