
import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'

import { AuthContext } from './AuthContext.js'
import {
  getCurrentUser,
  login as loginRequest,
} from '../services/authService'

const TOKEN_KEY = 'partner_livefarms_token'

export function AuthProvider({ children }) {
  const [token, setToken] = useState(
    () => sessionStorage.getItem(TOKEN_KEY),
  )

  const [user, setUser] = useState(null)

  const [isLoading, setIsLoading] = useState(
    () => Boolean(sessionStorage.getItem(TOKEN_KEY)),
  )

  // Capture the token available when the provider initializes.
  const initialToken = useRef(token)

  // Prevent outdated asynchronous requests from changing auth state.
  const requestVersion = useRef(0)

  const logout = useCallback(() => {
    requestVersion.current += 1

    sessionStorage.removeItem(TOKEN_KEY)

    setToken(null)
    setUser(null)
    setIsLoading(false)
  }, [])

  const login = useCallback(async (credentials) => {
    const response = await loginRequest(credentials)

    if (!response?.access_token || !response?.user) {
      throw new Error('Invalid login response from server.')
    }

    requestVersion.current += 1

    sessionStorage.setItem(TOKEN_KEY, response.access_token)

    setToken(response.access_token)
    setUser(response.user)
    setIsLoading(false)

    return response.user
  }, [])

  // Restore and validate an existing session once during initialization.
  useEffect(() => {
    const storedToken = initialToken.current

    if (!storedToken) {
      return undefined
    }

    const version = ++requestVersion.current
    let isMounted = true

    async function validateSession() {
      try {
        const response = await getCurrentUser(storedToken)

        if (isMounted && requestVersion.current === version) {
          setUser(response.user)
        }
      } catch {
        if (isMounted && requestVersion.current === version) {
          sessionStorage.removeItem(TOKEN_KEY)
          setToken(null)
          setUser(null)
        }
      } finally {
        if (isMounted && requestVersion.current === version) {
          setIsLoading(false)
        }
      }
    }

    validateSession()

    return () => {
      isMounted = false
    }
  }, [])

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
