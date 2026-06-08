import { create } from 'zustand'

interface User {
  id: string
  username: string
  nickname: string
  avatar_url: string
  role: string
  status: string
}

interface AuthState {
  token: string | null
  user: User | null
  isAuthenticated: boolean
  setAuth: (token: string, user: User) => void
  updateUser: (user: User) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>((set) => ({
  token: sessionStorage.getItem('token'),
  user: null,
  isAuthenticated: !!sessionStorage.getItem('token'),
  setAuth: (token, user) => {
    sessionStorage.setItem('token', token)
    set({ token, user, isAuthenticated: true })
  },
  updateUser: (user) => set({ user }),
  logout: () => {
    sessionStorage.removeItem('token')
    sessionStorage.removeItem('chat_session_id')
    set({ token: null, user: null, isAuthenticated: false })
  },
}))
