import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { setRole } from '../api/auth'
import { useAuthStore } from '../store/authStore'

export default function RoleSelectPage() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const updateUser = useAuthStore((s) => s.updateUser)
  const navigate = useNavigate()

  const handleSelect = async (role: string) => {
    setLoading(true)
    setError('')
    try {
      const data = await setRole(role)
      updateUser(data.user)
      navigate('/')
    } catch (err: any) {
      setError(err.response?.data?.detail || '操作失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary-50 to-orange-50">
      <div className="text-center max-w-lg px-8">
        <h1 className="text-3xl font-bold text-gray-800 mb-2">欢迎来到小投虾</h1>
        <p className="text-gray-500 mb-8">请选择您的身份，我们将为您提供专属服务</p>
        {error && <div className="text-red-500 text-sm bg-red-50 p-3 rounded-lg mb-4">{error}</div>}
        <div className="grid grid-cols-2 gap-4">
          <button
            onClick={() => handleSelect('investor')}
            disabled={loading}
            className="p-8 bg-white rounded-2xl shadow-md hover:shadow-lg hover:border-primary-500 border-2 border-transparent transition-all disabled:opacity-50"
          >
            <div className="text-5xl mb-4">💰</div>
            <div className="text-xl font-bold text-gray-800 mb-2">我是投资人</div>
            <div className="text-sm text-gray-500">浏览项目、发现好项目</div>
          </button>
          <button
            onClick={() => handleSelect('founder')}
            disabled={loading}
            className="p-8 bg-white rounded-2xl shadow-md hover:shadow-lg hover:border-green-500 border-2 border-transparent transition-all disabled:opacity-50"
          >
            <div className="text-5xl mb-4">🚀</div>
            <div className="text-xl font-bold text-gray-800 mb-2">我是项目方</div>
            <div className="text-sm text-gray-500">发布项目、寻求融资</div>
          </button>
        </div>
      </div>
    </div>
  )
}
