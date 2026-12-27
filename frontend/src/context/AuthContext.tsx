import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, getStoredToken, setStoredToken } from '../api'
import type { DietType, User } from '../types'

interface AuthContextValue {
  user: User | null
  token: string | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: {
    email: string
    name: string
    password: string
    diet: DietType
    allergens: string[]
    default_budget: number
    default_city: string
  }) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
  setUser: React.Dispatch<React.SetStateAction<User | null>>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(() => getStoredToken())
  const [loading, setLoading] = useState(true)

  const refreshUser = useCallback(async () => {
    const existing = getStoredToken()
    if (!existing) {
      setUser(null)
      setToken(null)
      setLoading(false)
      return
    }
    try {
      const me = await api.me()
      setUser(me)
      setToken(existing)
    } catch {
      setStoredToken(null)
      setUser(null)
      setToken(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const login = useCallback(async (email: string, password: string) => {
    const res = await api.login({ email, password })
    setStoredToken(res.token)
    setToken(res.token)
    setUser(res.user)
  }, [])

  const register = useCallback(
    async (payload: {
      email: string
      name: string
      password: string
      diet: DietType
      allergens: string[]
      default_budget: number
      default_city: string
    }) => {
      const res = await api.register(payload)
      setStoredToken(res.token)
      setToken(res.token)
      setUser(res.user)
    },
    []
  )

  const logout = useCallback(() => {
    setStoredToken(null)
    setToken(null)
    setUser(null)
  }, [])

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser, setUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}

