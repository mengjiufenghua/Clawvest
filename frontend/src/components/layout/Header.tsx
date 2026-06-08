import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'

export default function Header() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <header className="bg-gradient-to-r from-primary-600 to-orange-500 sticky top-0 z-50 h-14">
      <div className="max-w-full mx-auto px-6 h-full flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 font-bold text-xl text-white">
          🦞 小投虾
        </Link>

        <div className="flex items-center gap-4">
          {user && (
            <>
              <Link to="/notifications" className="text-white/80 hover:text-white text-lg">
                🔔
              </Link>
              <Link to="/profile" className="flex items-center gap-2 hover:opacity-80">
                <div className="w-7 h-7 rounded-full bg-white/30 flex items-center justify-center text-white font-bold text-xs">
                  {user.nickname[0]}
                </div>
                <span className="text-sm text-white/90">{user.nickname}</span>
              </Link>
              <button onClick={handleLogout} className="text-sm text-white/70 hover:text-white">
                退出
              </button>
            </>
          )}
          {!user && (
            <Link to="/login" className="text-sm text-white/80 hover:text-white">
              登录
            </Link>
          )}
        </div>
      </div>
    </header>
  )
}
