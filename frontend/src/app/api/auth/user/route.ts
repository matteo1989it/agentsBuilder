/**
 * Get current user information from LogTo session.
 *
 * Returns user claims if authenticated, 401 if not.
 */

import { NextRequest, NextResponse } from 'next/server'
import { getLogtoContext } from '@logto/next/server-actions'
import { logtoConfig } from '@/lib/auth/logto-config'

export async function GET(request: NextRequest) {
  try {
    const { claims } = await getLogtoContext(logtoConfig, request)

    if (!claims) {
      return NextResponse.json({ error: 'Not authenticated' }, { status: 401 })
    }

    return NextResponse.json(claims)
  } catch (error) {
    console.error('Error fetching user:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
