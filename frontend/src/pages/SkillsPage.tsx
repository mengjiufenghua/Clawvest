import { useState, useEffect, useRef } from 'react'
import client from '../api/client'

const CATEGORY_ICONS: Record<string, string> = { office: '📎', ai: '🤖', productivity: '⚡', data: '📈', dev: '💻', integration: '🔌' }

export default function SkillsPage() {
  const [skills, setSkills] = useState<any[]>([])
  const [categories, setCategories] = useState<string[]>([])
  const [filter, setFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const fileRef = useRef<HTMLInputElement>(null)

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.name.endsWith('.py')) { alert('只支持 .py 文件'); return }
    const form = new FormData()
    form.append('file', file)
    try {
      await client.post('/skills/upload?name=' + encodeURIComponent(file.name.replace('.py','')) + '&scope=all&category=custom', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      load()
      alert('Skill 上传成功！重启后端后生效')
    } catch (err: any) {
      alert(err.response?.data?.detail || '上传失败')
    }
    if (fileRef.current) fileRef.current.value = ''
  }

  const load = async () => {
    setLoading(true)
    const catRes = await client.get('/skills/categories')
    setCategories(catRes.data.items)
    const res = await client.get('/skills/catalog', { params: { category: filter } })
    setSkills(res.data.items)
    setLoading(false)
  }

  useEffect(() => { load() }, [filter])

  const handleInstall = async (id: string) => {
    await client.post(`/skills/install/${id}`)
    load()
  }

  const handleUninstall = async (id: string) => {
    if (!confirm('卸载此 Skill？已生成的数据不受影响。')) return
    await client.delete(`/skills/uninstall/${id}`)
    load()
  }

  const handleToggle = async (id: string, enabled: boolean) => {
    await client.put(`/skills/toggle/${id}`, { enabled: !enabled })
    load()
  }

  const installed = skills.filter(s => s.installed).length

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">🧩 Skill 功能库</h2>
          <p className="text-sm text-gray-500 mt-1">已安装 {installed}/{skills.length} 个 Skill</p>
        </div>
        <div className="flex gap-2">
          <input ref={fileRef} type="file" accept=".py" onChange={handleUpload} className="hidden" />
          <button onClick={() => fileRef.current?.click()}
            className="bg-purple-500 text-white px-3 py-2 rounded-lg text-sm hover:bg-purple-600">
            📤 上传 Skill
          </button>
        </div>
      </div>

      {/* Category filter */}
      <div className="flex gap-2 mb-6 flex-wrap">
        <button onClick={() => setFilter('')}
          className={`px-3 py-1.5 rounded-lg text-sm ${!filter ? 'bg-primary-500 text-white' : 'bg-white text-gray-600 border'}`}>
          全部
        </button>
        {categories.map(c => (
          <button key={c} onClick={() => setFilter(c)}
            className={`px-3 py-1.5 rounded-lg text-sm ${filter === c ? 'bg-primary-500 text-white' : 'bg-white text-gray-600 border'}`}>
            {CATEGORY_ICONS[c] || '📦'} {c}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="text-center py-12 text-gray-400">加载中...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {skills.map(s => (
            <div key={s.id} className={`bg-white rounded-xl p-5 shadow-sm border transition-all ${
              s.installed ? 'border-primary-200' : 'border-gray-100 hover:border-primary-200'
            }`}>
              <div className="flex items-start gap-3 mb-3">
                <span className="text-2xl">{s.icon}</span>
                <div className="flex-1 min-w-0">
                  <h3 className="font-bold text-gray-800 text-sm">{s.name}</h3>
                  <div className="flex items-center gap-2 text-xs text-gray-400 mt-0.5">
                    <span>{s.author}</span>
                    <span>· v{s.version}</span>
                    {s.scope === 'personal' && <span className="text-[10px] bg-purple-100 text-purple-600 px-1 rounded">个人</span>}
                    {s.scope === 'group' && <span className="text-[10px] bg-blue-100 text-blue-600 px-1 rounded">群</span>}
                  </div>
                </div>
                {s.installed && (
                  <span className={`w-2 h-2 rounded-full ${s.enabled ? 'bg-green-400' : 'bg-gray-300'}`} title={s.enabled ? '已启用' : '已禁用'} />
                )}
              </div>
              <p className="text-xs text-gray-500 mb-4 line-clamp-2">{s.description}</p>
              <div className="flex items-center gap-2">
                {s.installed ? (
                  <>
                    <button onClick={() => handleToggle(s.id, s.enabled)}
                      className={`text-xs px-2.5 py-1 rounded-lg ${s.enabled ? 'bg-gray-100 text-gray-600' : 'bg-green-50 text-green-700'}`}>
                      {s.enabled ? '禁用' : '启用'}
                    </button>
                    <button onClick={() => handleUninstall(s.id)}
                      className="text-xs px-2.5 py-1 rounded-lg bg-red-50 text-red-500 hover:bg-red-100">
                      卸载
                    </button>
                  </>
                ) : (
                  <button onClick={() => handleInstall(s.id)}
                    className="text-xs px-3 py-1.5 rounded-lg bg-primary-500 text-white hover:bg-primary-600">
                    + 安装
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
