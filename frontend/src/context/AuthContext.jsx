
import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from 'react'
import { AuthContext } from './AuthContext.js'
import {
  getCurrentUser,
  login as loginRequest,
} from '../services/authService'

export function AuthProvider({ children }) {
  const [token, setToken] = useState(null)
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(false)

  const logout = useCallback(() => {
    setToken(null)
    setUser(null)
  }, [])

  const login = useCallback(async (credentials) => {
    const response = await loginRequest(credentials)

    if (!response?.access_token || !response?.user) {
      throw new Error('Invalid login response from server.')
    }

    setToken(response.access_token)
    setUser(response.user)

    return response.user
  }, [])

  useEffect(() => {
    let isMounted = true

    async function validateSession() {
      if (!token) {
        return
      }

      setIsLoading(true)

      try {
        const response = await getCurrentUser(token)

        if (isMounted) {
          setUser(response.user)
        }
      } catch {
        if (isMounted) {
          logout()
        }
      } finally {
        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    validateSession()

    return () => {
      isMounted = false
    }
  }, [token, logout])

  const value = useMemo(() => ({
    token,
    user,
    isLoading,
    isAuthenticated: Boolean(token && user),
    login,
    logout,
  }), [token, user, isLoading, login, logout])

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}
