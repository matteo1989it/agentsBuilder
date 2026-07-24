'use client'

/**
 * Protected route wrapper.
 *
 * Ensures user is authenticated before rendering children.
 * Shows loading state while checking authentication.
 * Redirects to sign-in if not authenticated.
 */

import { useRequireAuth } from '@/lib/auth/auth-context'
import { Loader2 } from 'lucide-react'

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useRequireAuth()

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin mx-auto text-primary" />
          <p className="text-muted-foreground">Loading...</p>
        </div>
      </div>
    )
  }

  if (!isAuthenticated) {
    return null // useRequireAuth will handle redirect
  }

  return <>{children}</>
}
