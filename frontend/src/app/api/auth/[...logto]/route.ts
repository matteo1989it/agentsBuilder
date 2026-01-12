/**
 * LogTo authentication API routes.
 *
 * This catch-all route handles all LogTo authentication flows:
 * - /api/auth/sign-in - Initiates sign-in
 * - /api/auth/sign-out - Signs out the user
 * - /api/auth/callback - Handles OAuth callback
 * - /api/auth/sign-out-callback - Handles sign-out callback
 */

import { handleAuthRoutes } from '@logto/next/server-actions'
import { logtoConfig } from '@/lib/auth/logto-config'
import { NextRequest } from 'next/server'

export async function GET(
  request: NextRequest,
  context: { params: { logto: string[] } }
) {
  return handleAuthRoutes(logtoConfig)(request, context)
}

export async function POST(
  request: NextRequest,
  context: { params: { logto: string[] } }
) {
  return handleAuthRoutes(logtoConfig)(request, context)
}
