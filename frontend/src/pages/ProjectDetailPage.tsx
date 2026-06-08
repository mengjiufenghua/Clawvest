import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { getProject, ProjectDetail as ProjectDetailType } from '../api/projects'
import { checkFavorite, addFavorite, removeFavorite } from '../api/favorites'
import { useAuthStore } from '../store/authStore'
import client from '../api/client'

const INDUSTRY_MAP: Record<string, string> = {
  '': '未填写', ai: 'AI人工智能', hard_tech: '硬科技', healthcare: '医疗健康',
  consumer: '消费', enterprise: '企业服务', education: '教育', fintech: '金融科技', other: '其他',
}
const REGION_MAP: Record<string, string> = {
  '': '未填写', shenzhen: '深圳', beijing: '北京', shanghai: '上海',
  hangzhou: '杭州', guangzhou: '广州', chengdu: '成都', other: '其他',
}
const STAGE_MAP: Record<string, string> = {
  '': '未填写', angel: '天使轮', pre_a: 'Pre-A轮', a: 'A轮', b: 'B轮', c_plus: 'C轮及以上',
}

export default function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>()
  const user = useAuthStore((s) => s.user)
  const [project, setProject] = useState<ProjectDetailType | null>(null)
  const [loading, setLoading] = useState(true)
  const [favorited, setFavorited] = useState(false)
  const [comments, setComments] = useState<any[]>([])
  const [commentText, setCommentText] = useState('')
  const [rating, setRating] = useState(0)
  const [tab, setTab] = useState('overview')

  useEffect(() => {
    if (!id) return
    setLoading(true)
    getProject(id).then((data) => {
      setProject(data.project)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [id])

  useEffect(() => {
    if (!id || !user) return
    checkFavorite(id).then((data) => setFavorited(data.favorited)).catch(() => {})
    client.get(`/projects/${id}/comments`).then((r) => setComments(r.data.items)).catch(() => {})
  }, [id, user])

  const toggleFavorite = async () => {
    if (!id) return
    try {
      if (favorited) {
        await removeFavorite(id)
        setFavorited(false)
        if (project) setProject({ ...project, favorite_count: project.favorite_count - 1 })
      } else {
        await addFavorite(id)
        setFavorited(true)
        if (project) setProject({ ...project, favorite_count: project.favorite_count + 1 })
      }
    } catch {}
  }

  const submitComment = async () => {
    if (!id || !commentText.trim()) return
    try {
      const r = await client.post(`/projects/${id}/comments`, { content: commentText, rating })
      setComments((prev) => [r.data.comment, ...prev])
      setCommentText('')
      setRating(0)
    } catch {}
  }

  if (loading) return <div className="text-center py-16 text-gray-500">加载中...</div>
  if (!project) return <div className="text-center py-16 text-gray-500">项目不存在</div>

  const tabs = [
    { key: 'overview', label: '项目概述' },
    { key: 'team', label: '团队' },
    { key: 'product', label: '产品' },
    { key: 'market', label: '市场' },
    { key: 'funding', label: '融资' },
  ]

  return (
    <div className="max-w-4xl mx-auto">
      {/* Header Card */}
      <div className="bg-white rounded-xl shadow-sm p-6 mb-6">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <h1 className="text-2xl font-bold text-gray-800 mb-2">{project.name}</h1>
            <p className="text-gray-500 mb-3">{project.tagline}</p>
            <div className="flex flex-wrap gap-2 mb-4">
              <span className="px-2.5 py-1 bg-blue-50 text-blue-700 rounded-full text-sm font-medium">
                {INDUSTRY_MAP[project.industry]}
              </span>
              <span className="px-2.5 py-1 bg-green-50 text-green-700 rounded-full text-sm font-medium">
                {REGION_MAP[project.region]}
              </span>
              <span className="px-2.5 py-1 bg-orange-50 text-orange-700 rounded-full text-sm font-medium">
                {STAGE_MAP[project.stage]}
              </span>
              <span className="px-2.5 py-1 bg-purple-50 text-purple-700 rounded-full text-sm font-medium">
                {project.amount ? `${project.amount}万` : '金额未公开'}
              </span>
            </div>
          </div>
          <button
            onClick={toggleFavorite}
            className={`flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${
              favorited
                ? 'bg-red-50 text-red-500 border border-red-200'
                : 'bg-gray-50 text-gray-600 border border-gray-200 hover:border-red-200 hover:text-red-500'
            }`}
          >
            {favorited ? '❤️ 已收藏' : '🤍 收藏'}
            <span className="text-xs ml-1">({project.favorite_count})</span>
          </button>
        </div>
        <div className="flex gap-4 text-sm text-gray-400 mt-2">
          <span>👁 {project.view_count} 次浏览</span>
          <span>💬 {project.comment_count} 条评论</span>
        </div>
      </div>

      {/* Tabs */}
      <div className="bg-white rounded-xl shadow-sm overflow-hidden mb-6">
        <div className="flex border-b border-gray-100">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`flex-1 py-3 text-sm font-medium transition-colors ${
                tab === t.key
                  ? 'text-primary-600 border-b-2 border-primary-500 bg-primary-50/50'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="p-6 text-gray-700 leading-relaxed whitespace-pre-wrap text-sm">
          {tab === 'overview' && (project.description || '暂无项目概述')}
          {tab === 'team' && (project.team_info || '暂无团队信息')}
          {tab === 'product' && (project.product_info || '暂无产品介绍')}
          {tab === 'market' && (project.market_info || '暂无市场分析')}
          {tab === 'funding' && (project.funding_purpose || '暂无融资用途说明')}
        </div>
      </div>

      {/* BP Section */}
      {project.bp_summary && (
        <div className="bg-white rounded-xl shadow-sm p-6 mb-6">
          <h3 className="font-bold text-gray-800 mb-3">📄 BP 摘要</h3>
          <p className="text-gray-600 text-sm leading-relaxed whitespace-pre-wrap">{project.bp_summary}</p>
        </div>
      )}

      {/* Comments */}
      <div className="bg-white rounded-xl shadow-sm p-6">
        <h3 className="font-bold text-gray-800 mb-4">💬 评论 ({comments.length})</h3>

        <div className="mb-6 p-4 bg-gray-50 rounded-xl">
          <div className="flex items-center gap-1 mb-3">
            {[1, 2, 3, 4, 5].map((s) => (
              <button key={s} onClick={() => setRating(s)}
                className={`text-xl ${s <= rating ? 'text-yellow-400' : 'text-gray-300'}`}>
                ★
              </button>
            ))}
          </div>
          <textarea
            value={commentText}
            onChange={(e) => setCommentText(e.target.value)}
            placeholder="写下你对这个项目的看法..."
            className="w-full border border-gray-300 rounded-xl px-4 py-2.5 text-sm focus:ring-2 focus:ring-primary-500 focus:border-transparent outline-none resize-none"
            rows={3}
          />
          <button
            onClick={submitComment}
            disabled={!commentText.trim()}
            className="mt-2 bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600 disabled:opacity-50"
          >
            发表评论
          </button>
        </div>

        {comments.length === 0 ? (
          <p className="text-gray-400 text-sm text-center py-4">暂无评论</p>
        ) : (
          <div className="space-y-4">
            {comments.map((c: any) => (
              <div key={c.id} className="border-b border-gray-100 pb-4 last:border-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-medium text-sm text-gray-800">{c.nickname || '匿名'}</span>
                  <div className="text-yellow-400 text-xs">{'★'.repeat(c.rating || 0)}</div>
                  <span className="text-xs text-gray-400">{c.created_at?.slice(0, 10)}</span>
                </div>
                <p className="text-sm text-gray-600">{c.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
