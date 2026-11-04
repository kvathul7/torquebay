import {
  createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode,
} from 'react'
import { api, errorMessage, setUnauthorizedHandler } from '../api/client'
import type { Permissions, SessionUser, SettingsSummary } from '../api/types'

interface AuthState {
  loading: boolean
  user: SessionUser | null
  settings: SettingsSummary | null
  setupRequired: boolean
  backendDown: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshSession: () => Promise<void>
  refreshSettings: () => Promise<void>
  can: (permission: keyof Permissions) => boolean
}

const AuthContext = createContext<AuthState | null>(null)

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [loading, setLoading] = useState(true)
  const [user, setUser] = useState<SessionUser | null>(null)
  const [settings, setSettings] = useState<SettingsSummary | null>(null)
  const [setupRequired, setSetupRequired] = useState(false)
  const [backendDown, setBackendDown] = useState(false)

  const refreshSettings = useCallback(async () => {
    try {
      const { data } = await api.get<SettingsSummary>('/settings/summary')
      setSettings(data)
    } catch {
      // Settings are a nicety; a failure here must not block the app.
    }
  }, [])

  const refreshSession = useCallback(async () => {
    try {
      const { data } = await api.get<SessionUser>('/auth/session')
      if (data.authenticated) {
        setUser(data)
        await refreshSettings()
      } else {
        setUser(null)
      }
      setBackendDown(false)
    } catch (e) {
      setUser(null)
      if (errorMessage(e).includes('not responding')) setBackendDown(true)
    }
  }, [refreshSettings])

  // One startup probe: is the backend up, does it need setting up, are we signed in?
  useEffect(() => {
    let cancelled = false
    const boot = async () => {
      try {
        const { data } = await api.get<{ setupRequired: boolean }>('/setup/status')
        if (cancelled) return
        setSetupRequired(data.setupRequired)
        if (!data.setupRequired) await refreshSession()
        setBackendDown(false)
      } catch (e) {
        if (!cancelled) setBackendDown(errorMessage(e).includes('not responding'))
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    boot()
    return () => { cancelled = true }
  }, [refreshSession])

  // If the server ever reports the session gone, drop straight to the login screen.
  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null))
    return () => setUnauthorizedHandler(null)
  }, [])

  const login = useCallback(async (username: string, password: string) => {
    const { data } = await api.post<SessionUser>('/auth/login', { username, password })
    setUser(data)
    setSetupRequired(false)
    await refreshSettings()
  }, [refreshSettings])

  const logout = useCallback(async () => {
    try {
      await api.post('/auth/logout')
    } finally {
      setUser(null)
    }
  }, [])

  const can = useCallback(
    (permission: keyof Permissions) => Boolean(user?.permissions?.[permission]),
    [user],
  )

  const value = useMemo<AuthState>(() => ({
    loading, user, settings, setupRequired, backendDown,
    login, logout, refreshSession, refreshSettings, can,
  }), [loading, user, settings, setupRequired, backendDown,
       login, logout, refreshSession, refreshSettings, can])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
