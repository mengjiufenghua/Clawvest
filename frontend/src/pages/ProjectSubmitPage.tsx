import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { createProject, updateProject, submitProject } from '../api/projects'
import { uploadSpaceFile } from '../api/space'
import { sendMessage } from '../api/chat'

const STEPS = ['基本信息', '团队', '产品', '市场', '融资']
const FIELDS_PER_STEP: Record<number, string[]> = {
  0: ['name', 'tagline', 'industry', 'region', 'stage', 'amount', 'description'],
  1: ['team_info'],
  2: ['product_info'],
  3: ['market_info'],
  4: ['funding_purpose'],
}

const INDUSTRY_OPTIONS = [
  { v: '', l: '请选择行业' }, { v: 'ai', l: 'AI人工智能' }, { v: 'hard_tech', l: '硬科技' },
  { v: 'healthcare', l: '医疗健康' }, { v: 'consumer', l: '消费' }, { v: 'enterprise', l: '企业服务' },
  { v: 'education', l: '教育' }, { v: 'fintech', l: '金融科技' }, { v: 'other', l: '其他' },
]
const REGION_OPTIONS = [
  { v: '', l: '请选择地区' }, { v: 'shenzhen', l: '深圳' }, { v: 'beijing', l: '北京' },
  { v: 'shanghai', l: '上海' }, { v: 'hangzhou', l: '杭州' }, { v: 'guangzhou', l: '广州' },
  { v: 'chengdu', l: '成都' }, { v: 'other', l: '其他' },
]
const STAGE_OPTIONS = [
  { v: '', l: '请选择轮次' }, { v: 'angel', l: '天使轮' }, { v: 'pre_a', l: 'Pre-A轮' },
  { v: 'a', l: 'A轮' }, { v: 'b', l: 'B轮' }, { v: 'c_plus', l: 'C轮及以上' },
]

export default function ProjectSubmitPage() {
  const navigate = useNavigate()
  const [step, setStep] = useState(0)
  const [form, setForm] = useState<Record<string, string | number>>({})
  const [projectId, setProjectId] = useState('')
  const [saving, setSaving] = useState(false)
  const [bpUploading, setBpUploading] = useState(false)
  const [bpResult, setBpResult] = useState<any>(null)
  const [bpError, setBpError] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)

  const setField = (key: string, value: string | number) => {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  const handleBPUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setBpError('')
    setBpUploading(true)
    try {
      // 1. Upload to space
      const spaceData = await uploadSpaceFile(file)
      // 2. Send to chat for BP parsing
      const chatData = await sendMessage(
        `上传了BP: ${spaceData.filename}`,
        undefined, 'web', 'keyword',
        { file_id: spaceData.file_path, filename: spaceData.filename }
      )
      // 3. Parse the returned fields from chat response
      const text = chatData.text || ''
      const fields: Record<string, any> = {}
      // Try to extract fields from the response text
      const fieldMap: Record<string, string> = {
        'name': 'name', 'tagline': 'tagline', 'industry': 'industry',
        'region': 'region', 'stage': 'stage', 'amount': 'amount',
        'description': 'description', 'team_info': 'team_info',
        'product_info': 'product_info', 'market_info': 'market_info',
        'funding_purpose': 'funding_purpose',
      }
      for (const line of text.split('\n')) {
        const match = line.match(/✅\s*(\w+):\s*(.+)/)
        if (match && fieldMap[match[1]]) {
          const val = match[2].trim()
          fields[fieldMap[match[1]]] = match[1] === 'amount' ? parseInt(val) || 0 : val
        }
      }
      setBpResult({ fields, filename: spaceData.filename })
      if (Object.keys(fields).length > 0) {
        setForm((prev) => {
          const merged = { ...prev }
          for (const [k, v] of Object.entries(fields)) {
            if (v && !merged[k]) merged[k] = v as any
          }
          return merged
        })
      } else {
        setBpError('未能从BP中提取到信息，请手动填写')
      }
    } catch {
      setBpError('上传失败，请重试')
    } finally {
      setBpUploading(false)
    }
  }

  const handleSaveOrCreate = async () => {
    setSaving(true)
    try {
      if (projectId) {
        await updateProject(projectId, form)
      } else {
        const data = await createProject(form)
        setProjectId(data.project.id)
        navigate(`/project/${data.project.id}`, { replace: true })
      }
    } catch { /* draft save is idempotent */ }
    setSaving(false)
  }

  const handleSubmit = async () => {
    if (!projectId) return
    setSaving(true)
    try {
      await submitProject(projectId)
      navigate(`/project/${projectId}`)
    } catch {}
    setSaving(false)
  }

  const requiredFields = ['name', 'tagline', 'industry', 'region', 'stage', 'amount']
  const currentMissing = FIELDS_PER_STEP[step]?.filter((f) => requiredFields.includes(f) && !form[f])
  const canNext = currentMissing?.length === 0

  return (
    <div className="max-w-3xl mx-auto">
      <h2 className="text-2xl font-bold text-gray-800 mb-6">提交项目</h2>

      {/* Step Indicator */}
      <div className="flex mb-8">
        {STEPS.map((s, i) => (
          <div key={i} className="flex-1 flex items-center">
            <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold ${
              i <= step ? 'bg-primary-500 text-white' : 'bg-gray-200 text-gray-500'
            }`}>
              {i + 1}
            </div>
            <span className={`ml-2 text-sm ${i <= step ? 'text-primary-600 font-medium' : 'text-gray-400'}`}>
              {s}
            </span>
            {i < STEPS.length - 1 && (
              <div className={`flex-1 h-0.5 mx-4 ${i < step ? 'bg-primary-500' : 'bg-gray-200'}`} />
            )}
          </div>
        ))}
      </div>

      {/* BP Upload Section (always visible on step 0) */}
      {step === 0 && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-5 mb-6">
          <div className="flex items-start gap-3">
            <span className="text-2xl">📤</span>
            <div className="flex-1">
              <h3 className="font-bold text-gray-800 mb-1">上传BP自动填充</h3>
              <p className="text-sm text-gray-500 mb-3">上传PDF商业计划书，AI将自动提取项目信息并填充表单</p>
              <input
                ref={fileRef}
                type="file"
                accept=".pdf,.ppt,.pptx"
                onChange={handleBPUpload}
                className="hidden"
              />
              <button
                onClick={() => fileRef.current?.click()}
                disabled={bpUploading}
                className="bg-amber-500 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-amber-600 disabled:opacity-50"
              >
                {bpUploading ? '上传解析中...' : '选择BP文件（PDF）'}
              </button>
              <span className="text-xs text-gray-400 ml-3">文件不超过50MB</span>
              {bpError && <p className="text-red-500 text-sm mt-2">{bpError}</p>}
              {bpResult && !bpResult.error && (
                <div className="mt-3 text-sm text-green-700 bg-green-50 rounded-lg p-3">
                  ✅ BP解析完成！已自动填充 {Object.keys(bpResult.fields || {}).length} 个字段。
                  {bpResult.missing_fields?.length > 0 && (
                    <span className="text-amber-600 ml-2">
                      待补充: {bpResult.missing_fields.join(', ')}
                    </span>
                  )}
                  <div className="mt-2">
                    <button
                      onClick={async () => {
                        if (!projectId) {
                          const data = await createProject(form)
                          setProjectId(data.project.id)
                          await submitProject(data.project.id)
                          navigate(`/project/${data.project.id}`)
                        } else {
                          await updateProject(projectId, form)
                          await submitProject(projectId)
                          navigate(`/project/${projectId}`)
                        }
                      }}
                      disabled={saving}
                      className="bg-green-500 text-white px-4 py-1.5 rounded-lg text-sm font-medium hover:bg-green-600 disabled:opacity-50"
                    >
                      🚀 一键发布
                    </button>
                    <span className="text-xs text-gray-400 ml-2">跳过手动填写，直接提交审核</span>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Form Fields */}
      <div className="bg-white rounded-xl shadow-sm p-6 mb-6">
        {step === 0 && (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">项目名称 *</label>
              <input value={form.name || ''} onChange={(e) => setField('name', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none"
                placeholder="例如：智感科技" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">一句话介绍 *</label>
              <input value={form.tagline || ''} onChange={(e) => setField('tagline', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none"
                placeholder="30字以内概括项目亮点" maxLength={50} />
            </div>
            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">行业 *</label>
                <select value={form.industry || ''} onChange={(e) => setField('industry', e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none">
                  {INDUSTRY_OPTIONS.map((o) => <option key={o.v} value={o.v}>{o.l}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">地区 *</label>
                <select value={form.region || ''} onChange={(e) => setField('region', e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none">
                  {REGION_OPTIONS.map((o) => <option key={o.v} value={o.v}>{o.l}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">轮次 *</label>
                <select value={form.stage || ''} onChange={(e) => setField('stage', e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none">
                  {STAGE_OPTIONS.map((o) => <option key={o.v} value={o.v}>{o.l}</option>)}
                </select>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">融资金额（万元）*</label>
              <input type="number" value={form.amount || ''} onChange={(e) => setField('amount', parseInt(e.target.value) || 0)}
                className="w-48 border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none"
                placeholder="例如：500" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">项目简介</label>
              <textarea value={form.description || ''} onChange={(e) => setField('description', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none resize-none"
                rows={4} placeholder="2-3句话介绍项目做什么、解决什么问题" />
            </div>
          </div>
        )}

        {step === 1 && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">团队介绍</label>
            <textarea value={form.team_info || ''} onChange={(e) => setField('team_info', e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none resize-none"
              rows={8} placeholder="介绍创始团队背景、核心成员经历、团队优势等" />
          </div>
        )}
        {step === 2 && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">产品介绍</label>
            <textarea value={form.product_info || ''} onChange={(e) => setField('product_info', e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none resize-none"
              rows={8} placeholder="产品/服务的核心功能、技术优势、目标用户等" />
          </div>
        )}
        {step === 3 && (
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">市场分析</label>
            <textarea value={form.market_info || ''} onChange={(e) => setField('market_info', e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none resize-none"
              rows={8} placeholder="市场规模、增长趋势、竞品分析、目标客户画像等" />
          </div>
        )}
        {step === 4 && (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">融资用途</label>
              <textarea value={form.funding_purpose || ''} onChange={(e) => setField('funding_purpose', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 outline-none resize-none"
                rows={6} placeholder="融资金额将如何使用？人员扩充、研发投入、市场推广等" />
            </div>
            {/* Summary */}
            <div className="bg-gray-50 rounded-xl p-4">
              <h4 className="font-medium text-gray-800 mb-2">提交摘要</h4>
              <div className="text-sm text-gray-600 space-y-1">
                <p><strong>项目：</strong>{form.name || '未填写'}</p>
                <p><strong>行业：</strong>{INDUSTRY_OPTIONS.find((o) => o.v === form.industry)?.l || '未选择'}</p>
                <p><strong>地区：</strong>{REGION_OPTIONS.find((o) => o.v === form.region)?.l || '未选择'}</p>
                <p><strong>轮次：</strong>{STAGE_OPTIONS.find((o) => o.v === form.stage)?.l || '未选择'}</p>
                <p><strong>金额：</strong>{form.amount ? `${form.amount}万` : '未填写'}</p>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Navigation */}
      <div className="flex justify-between">
        <button
          onClick={() => setStep((s) => Math.max(0, s - 1))}
          disabled={step === 0}
          className="px-6 py-2.5 border border-gray-300 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-50 disabled:opacity-30"
        >
          上一步
        </button>
        <div className="flex gap-3">
          <button
            onClick={handleSaveOrCreate}
            disabled={saving}
            className="px-6 py-2.5 border border-gray-300 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-50 disabled:opacity-50"
          >
            保存草稿
          </button>
          {step < STEPS.length - 1 ? (
            <button
              onClick={() => setStep((s) => s + 1)}
              disabled={!canNext}
              className="px-6 py-2.5 bg-primary-500 text-white rounded-lg text-sm font-medium hover:bg-primary-600 disabled:opacity-50"
            >
              下一步
            </button>
          ) : (
            <button
              onClick={handleSubmit}
              disabled={saving}
              className="px-6 py-2.5 bg-green-500 text-white rounded-lg text-sm font-medium hover:bg-green-600 disabled:opacity-50"
            >
              提交审核
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
