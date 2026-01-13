/**
 * Get current user information from LogTo session.
 *
 * Returns user claims if authenticated, 401 if not.
 */

import { NextRequest, NextResponse } from 'next/server'
import LogtoClient from '@logto/next/server-actions'
import { logtoConfig } from '@/lib/auth/logto-config'

const client = new LogtoClient(logtoConfig)

export async function GET(request: NextRequest) {
  try {
    const cookieHeader = request.headers.get('cookie') ?? ''
    const cookieName = `logto:${logtoConfig.appId}`
    const cookie = cookieHeader.split(';').map(p => p.trim()).find(p => p.startsWith(`${cookieName}=`))?.slice(cookieName.length + 1) ?? ''
    console.log('user route cookie present:', !!cookie)
    const context = await client.getLogtoContext(cookie, { fetchUserInfo: true })
    const { claims, userInfo } = context

    if (!claims) {
      return NextResponse.json({ error: 'Not authenticated' }, { status: 401 })
    }

    // Extract roles and customData from claims or userInfo
    const roles = claims?.roles ?? userInfo?.roles ?? null
    const customData = claims?.customData ?? userInfo?.custom_data ?? userInfo?.customData ?? null

    const response = {
      claims,
      userInfo,
      roles,
      customData,
    }

    console.log('user route response:', response)

    return NextResponse.json(response)
  } catch (error) {
    console.error('Error fetching user:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
