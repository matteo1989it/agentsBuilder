/**
 * Get access token for API authentication.
 *
 * Returns the access token from LogTo session.
 * This token is used to authenticate requests to the backend API.
 */

import { NextRequest, NextResponse } from 'next/server'
import { getLogtoContext } from '@logto/next/server-actions'
import { logtoConfig } from '@/lib/auth/logto-config'

export async function GET(request: NextRequest) {
  try {
    const { isAuthenticated, getAccessToken } = await getLogtoContext(logtoConfig, request)

    if (!isAuthenticated) {
      return NextResponse.json({ error: 'Not authenticated' }, { status: 401 })
    }

    const accessToken = await getAccessToken()

    if (!accessToken) {
      return NextResponse.json({ error: 'No access token available' }, { status: 401 })
    }

    return NextResponse.json({ accessToken })
  } catch (error) {
    console.error('Error fetching access token:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
