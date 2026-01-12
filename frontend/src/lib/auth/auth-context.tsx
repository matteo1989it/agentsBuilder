'use client'

/**
 * Authentication context and hooks.
 *
 * Provides:
 * - User information from LogTo
 * - Authentication state (loading, authenticated)
 * - Sign in/out functions
 * - Access token for API calls
 */

import React, { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import { apiClient } from '@/lib/api'

export interface User {
  id: string
  email?: string
  name?: string
  picture?: string
  username?: string
  roles?: string[]
  customData?: Record<string, any>
}

export interface AuthContextType {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  accessToken: string | null
  signIn: () => void
  signOut: () => void
  syncUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [rawUserData, setRawUserData] = useState<any>(null)
  const [accessToken, setAccessToken] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const router = useRouter()

  // Fetch user data and access token from our Next.js API route
  const fetchUserData = useCallback(async () => {
    try {
      setIsLoading(true)

      // Fetch session from NextAuth
      const userResponse = await fetch('/api/auth/session')

      if (!userResponse.ok) {
        // Not authenticated
        setUser(null)
        setAccessToken(null)
        return
      }

      const sessionData = await userResponse.json()
      setRawUserData(sessionData)

      // Fetch access token (idToken preferred) from our token endpoint
      const tokenResponse = await fetch('/api/auth/access-token')
      const tokenData = await tokenResponse.json()

      // tokenData may include both idToken (JWT) and accessToken (opaque). Prefer idToken for Authorization.
      const idToken = tokenData.idToken ?? tokenData.accessToken
      const opaqueAccess = tokenData.idToken ? tokenData.accessToken ?? null : null

      if (sessionData?.user && idToken) {
        const claims = sessionData.user as any
        const mappedUser: User = {
          id: claims.id || claims.sub || claims.user_id,
          email: claims.email,
          name: claims.name || claims.username,
          picture: claims.image || claims.picture,
          username: claims.username,
          roles: claims.roles || [],
          customData: claims.customData || claims.custom_data || null,
        }

        setUser(mappedUser)
        setAccessToken(idToken)

        // Set tokens in API client: idToken as Bearer (verifiable JWT), opaque access token as X-Access-Token if available
        apiClient.setToken(idToken)
        if (opaqueAccess) {
          apiClient.setAccessToken(opaqueAccess)
        }
      }
    } catch (error) {
      console.error('Failed to fetch user data:', error)
      setUser(null)
      setAccessToken(null)
    } finally {
      setIsLoading(false)
    }
  }, [])

  // Sync user with backend after successful authentication
  const syncUser = useCallback(async () => {
    if (!user || !accessToken) return

    try {
      // Get organization ID from environment or use default
      // In production, this might come from user claims or a separate API call
      const orgId = process.env.NEXT_PUBLIC_DEFAULT_ORG_ID || 'default-org'

      // Call backend to sync user from LogTo, include raw user data (claims + userInfo)
      await apiClient.syncUser(orgId, rawUserData)
      console.log('User synced with backend')
    } catch (error) {
      console.error('Failed to sync user with backend:', error)
    }
  }, [user, accessToken, rawUserData])

  // Load user data on mount
  useEffect(() => {
    fetchUserData()
  }, [fetchUserData])

  // Sync user with backend after login
  useEffect(() => {
    if (user && accessToken && !isLoading) {
      syncUser()
    }
  }, [user, accessToken, isLoading, syncUser])

  const signIn = useCallback(() => {
    // Redirect to NextAuth sign-in for the Logto provider
    window.location.href = '/api/auth/signin/logto'
  }, [])

  const signOut = useCallback(async () => {
    try {
      // Clear local state
      setUser(null)
      setAccessToken(null)
      apiClient.setToken('')

      // Redirect to NextAuth sign-out
      window.location.href = '/api/auth/signout'
    } catch (error) {
      console.error('Sign out error:', error)
    }
  }, [])

  const value: AuthContextType = {
    user,
    isAuthenticated: !!user,
    isLoading,
    accessToken,
    signIn,
    signOut,
    syncUser,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

/**
 * Hook to require authentication.
 * Redirects to sign-in if not authenticated.
 */
export function useRequireAuth() {
  const { isAuthenticated, isLoading, signIn } = useAuth()
  const router = useRouter()

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      signIn()
    }
  }, [isLoading, isAuthenticated, signIn, router])

  return { isAuthenticated, isLoading }
}
