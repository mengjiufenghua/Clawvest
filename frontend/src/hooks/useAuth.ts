import { useEffect } from 'react'
import { useAuthStore } from '../store/authStore'
import { getMe } from '../api/auth'

export function useAuth() {
  const { token, user, isAuthenticated, setAuth, updateUser, logout } = useAuthStore()

  useEffect(() => {
    if (token && !user) {
      getMe()
        .then((data) => updateUser(data.user))
        .catch(() => logout())
    }
  }, [token])

  return { token, user, isAuthenticated, setAuth, updateUser, logout }
}
