import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { listFavorites, removeFavorite } from '../api/favorites'
import { INDUSTRY_OPTIONS, REGION_OPTIONS, STAGE_OPTIONS } from '../utils/constants'

export default function FavoritesPage() {
  const [items, setItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const data = await listFavorites()
      setItems(data.items)
      setTotal(data.total)
    } finally {
      setLoading(false)
    }
  }
  useEffect(() => { load() }, [])

  const handleRemove = async (projectId: string) => {
    await removeFavorite(projectId)
    setItems((prev) => prev.filter((p) => p.id !== projectId))
    setTotal((t) => t - 1)
  }

  return (
    <div>
      <h2 className="text-2xl font-bold text-gray-800 mb-6">❤️ 我的收藏 ({total})</h2>
      {loading ? (
        <div className="text-center py-12 text-gray-500">加载中...</div>
      ) : items.length === 0 ? (
        <div className="text-center py-16 bg-white rounded-xl">
          <div className="text-4xl mb-3">📭</div>
          <p className="text-gray-500">还没有收藏任何项目</p>
          <Link to="/" className="text-primary-500 text-sm mt-2 inline-block">去项目广场看看 →</Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((p: any) => (
            <Link key={p.id} to={`/project/${p.id}`} className="block bg-white rounded-xl p-5 shadow-sm border border-gray-100 hover:shadow-md transition-shadow group">
              <h3 className="text-lg font-bold text-gray-800 mb-1 group-hover:text-primary-600">{p.name}</h3>
              <p className="text-gray-500 text-sm mb-3 line-clamp-2">{p.tagline}</p>
              <div className="flex flex-wrap gap-1.5 mb-3">
                <span className="px-2 py-0.5 bg-blue-50 text-blue-600 rounded text-xs">{INDUSTRY_OPTIONS[p.industry] || p.industry}</span>
                <span className="px-2 py-0.5 bg-green-50 text-green-600 rounded text-xs">{REGION_OPTIONS[p.region] || p.region}</span>
                <span className="px-2 py-0.5 bg-orange-50 text-orange-600 rounded text-xs">{STAGE_OPTIONS[p.stage] || p.stage}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-400">{p.amount ? `${p.amount}万` : '未公开'}</span>
                <button
                  onClick={(e) => { e.preventDefault(); handleRemove(p.id) }}
                  className="text-xs text-gray-400 hover:text-red-500 transition-colors"
                >
                  取消收藏
                </button>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
