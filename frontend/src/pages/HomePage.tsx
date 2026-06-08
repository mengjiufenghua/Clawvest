import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { listProjects, ProjectCard as ProjectCardType } from '../api/projects'
import { useAuthStore } from '../store/authStore'

const INDUSTRY_MAP: Record<string, string> = {
  ai: 'AI', hard_tech: '硬科技', healthcare: '医疗', consumer: '消费',
  enterprise: '企业服务', education: '教育', fintech: '金融科技', other: '其他',
}
const REGION_MAP: Record<string, string> = {
  shenzhen: '深圳', beijing: '北京', shanghai: '上海',
  hangzhou: '杭州', guangzhou: '广州', chengdu: '成都', other: '其他',
}
const STAGE_MAP: Record<string, string> = {
  angel: '天使轮', pre_a: 'Pre-A', a: 'A轮', b: 'B轮', c_plus: 'C轮及以上',
}

export default function HomePage() {
  const user = useAuthStore((s) => s.user)
  const [projects, setProjects] = useState<ProjectCardType[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState({ industry: '', region: '', stage: '', keyword: '', sort: 'newest' })
  const [page, setPage] = useState(1)

  const loadProjects = async () => {
    setLoading(true)
    const data = await listProjects({ ...filters, page, page_size: 12, user_id: user?.id || '' })
    setProjects(data.items)
    setTotal(data.total)
    setLoading(false)
  }

  useEffect(() => { loadProjects() }, [page, filters.sort])
  useEffect(() => { setPage(1); loadProjects() }, [filters.industry, filters.region, filters.stage, filters.keyword])

  const handleSearch = (e: React.FormEvent) => { e.preventDefault(); loadProjects() }

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-800 mb-1">项目广场</h2>
        <p className="text-gray-500 text-sm">发现优质创业项目</p>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl p-4 mb-6 shadow-sm">
        <form onSubmit={handleSearch} className="flex flex-wrap gap-3 items-end">
          <select value={filters.industry} onChange={e => setFilters({...filters, industry: e.target.value})}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">全部行业</option>
            {Object.entries(INDUSTRY_MAP).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <select value={filters.region} onChange={e => setFilters({...filters, region: e.target.value})}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">全部地区</option>
            {Object.entries(REGION_MAP).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <select value={filters.stage} onChange={e => setFilters({...filters, stage: e.target.value})}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="">全部轮次</option>
            {Object.entries(STAGE_MAP).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <input value={filters.keyword} onChange={e => setFilters({...filters, keyword: e.target.value})}
            placeholder="搜索项目名称..." className="border border-gray-300 rounded-lg px-3 py-2 text-sm flex-1 min-w-[200px]" />
          <select value={filters.sort} onChange={e => setFilters({...filters, sort: e.target.value})}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm">
            <option value="newest">最新</option>
            <option value="popular">最热</option>
          </select>
          <button type="submit" className="bg-primary-500 text-white px-4 py-2 rounded-lg text-sm hover:bg-primary-600">
            搜索
          </button>
        </form>
      </div>

      {/* Results */}
      {loading ? (
        <div className="text-center py-12 text-gray-500">加载中...</div>
      ) : total === 0 ? (
        <div className="text-center py-12 bg-white rounded-xl">
          <div className="text-4xl mb-2">📭</div>
          <p className="text-gray-500">暂无匹配项目</p>
          <p className="text-gray-400 text-sm">建议扩大筛选范围</p>
        </div>
      ) : (
        <>
          <p className="text-sm text-gray-500 mb-4">共 {total} 个项目</p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {projects.map(p => (
              <Link key={p.id} to={`/project/${p.id}`} className="bg-white rounded-xl p-5 shadow-sm hover:shadow-md transition-shadow cursor-pointer border border-transparent hover:border-primary-200 block relative">
                {p.status && p.status !== 'approved' && (
                  <span className={`absolute top-3 right-3 px-2 py-0.5 rounded text-[10px] font-medium ${
                    p.status === 'pending' ? 'bg-yellow-100 text-yellow-700' : 'bg-gray-100 text-gray-500'
                  }`}>
                    {p.status === 'draft' ? '草稿' : p.status === 'pending' ? '审核中' : p.status}
                  </span>
                )}
                <h3 className="text-lg font-bold text-gray-800 mb-1">{p.name}</h3>
                <p className="text-gray-500 text-sm mb-3 line-clamp-2">{p.tagline}</p>
                <div className="flex flex-wrap gap-1.5 mb-3">
                  <span className="px-2 py-0.5 bg-blue-50 text-blue-600 rounded text-xs">{INDUSTRY_MAP[p.industry] || p.industry}</span>
                  <span className="px-2 py-0.5 bg-green-50 text-green-600 rounded text-xs">{REGION_MAP[p.region] || p.region}</span>
                  <span className="px-2 py-0.5 bg-orange-50 text-orange-600 rounded text-xs">{STAGE_MAP[p.stage] || p.stage}</span>
                </div>
                <div className="flex items-center justify-between text-sm text-gray-400">
                  <span>{p.amount ? `${p.amount}万` : '未公开'}</span>
                  <span>{p.favorite_count} 收藏</span>
                </div>
              </Link>
            ))}
          </div>
          {total > 12 && (
            <div className="flex justify-center gap-2 mt-6">
              {Array.from({length: Math.ceil(total/12)}, (_, i) => (
                <button key={i} onClick={() => setPage(i+1)}
                  className={`px-3 py-1 rounded text-sm ${page === i+1 ? 'bg-primary-500 text-white' : 'bg-white text-gray-600 hover:bg-gray-100'}`}>
                  {i+1}
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
