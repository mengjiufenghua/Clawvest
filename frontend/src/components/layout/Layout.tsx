import { Outlet, Link, useLocation } from 'react-router-dom'
import Header from './Header'

const NAV = [
  { path: '/', label: '📊 项目广场' },
  { path: '/submit', label: '📤 发布项目' },
  { path: '/favorites', label: '❤️ 收藏' },
  { path: '/space', label: '📁 空间' },
  { path: '/friends', label: '👥 好友' },
  { path: '/groups', label: '💬 群聊' },
  { path: '/skills', label: '🧩 Skills' },
  { path: '/chat', label: '🦞 助手' },
]

export default function Layout() {
  const location = useLocation()

  return (
    <div className="min-h-screen bg-gray-50">
      <Header />
      <div className="flex">
        <aside className="w-56 bg-white border-r border-gray-200 min-h-[calc(100vh-56px)] sticky top-14">
          <nav className="px-3 py-4 space-y-1">
            {NAV.map((item) => (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  location.pathname === item.path
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                }`}
              >
                {item.label}
              </Link>
            ))}
          </nav>
          <div className="mx-3 mt-6 px-3 py-3 bg-gray-50 rounded-lg">
            <p className="text-xs text-gray-400 leading-relaxed">
              💡 找项目、发项目、收藏、上传BP，一站式创投对接
            </p>
          </div>
        </aside>

        <main className="flex-1 px-6 py-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
