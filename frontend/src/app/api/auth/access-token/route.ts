/**
 * Get access token for API authentication.
 *
 * Returns the access token from LogTo session.
 * This token is used to authenticate requests to the backend API.
 */

import { NextRequest, NextResponse } from 'next/server'
import { getServerSession } from 'next-auth/next'
import authOptions from '@/lib/auth/nextauth-options'
import LogtoClient from '@logto/next/server-actions'
import { logtoConfig } from '@/lib/auth/logto-config'

const client = new LogtoClient(logtoConfig)

function parseCookieValue(cookieHeader: string, name: string) {
  const parts = cookieHeader.split(';').map(p => p.trim())
  const found = parts.find(p => p.startsWith(`${name}=`))
  if (!found) return ''
  const idx = found.indexOf('=')
  return found.substring(idx + 1)
}

export async function GET(request: NextRequest) {
  try {
    // Prefer tokens from NextAuth session if available
    try {
      const session = await getServerSession(authOptions as any)
      if (session) {
        const idToken = (session as any).idToken ?? null
        const accessToken = (session as any).accessToken ?? null
        if (idToken || accessToken) {
          return NextResponse.json({ idToken, accessToken, alg: null })
        }
      }
    } catch (err) {
      console.debug('No NextAuth session available or failed to read it, falling back to Logto cookie flow')
    }

    const cookieHeader = request.headers.get('cookie') ?? ''
    const cookieName = `logto:${logtoConfig.appId}`
    const cookie = parseCookieValue(cookieHeader, cookieName)

    console.log('access-token route cookie present:', !!cookie)

    // Initialize session + storage inside client by calling getLogtoContext
    const context = await client.getLogtoContext(cookie)

    // Basic authenticated check
    if (!context?.claims) {
      return NextResponse.json({ error: 'Not authenticated' }, { status: 401 })
    }

    // Prefer ID token (JWT) for backend authentication — it's verifiable with JWKS
    let idToken: string | undefined
    let opaqueAccessToken: string | undefined
    try {
      const { nodeClient } = await (client as any).createNodeClientFromHeaders(cookie)
      idToken = await nodeClient.getIdToken()
      try {
        opaqueAccessToken = await nodeClient.getAccessToken()
      } catch (err) {
        // access token might not be present depending on the flow
        console.debug('No opaque access token available from nodeClient')
      }
    } catch (err) {
      console.error('Failed to get id token from nodeClient:', err)
    }

    if (!idToken && !opaqueAccessToken) {
      return NextResponse.json({ error: 'No token available' }, { status: 401 })
    }

    // Decode ID token header to inspect algorithm (if available)
    function decodeJwtHeader(token: string) {
      try {
        const headerB64 = token.split('.')[0]
        // base64url -> base64
        const b64 = headerB64.replace(/-/g, '+').replace(/_/g, '/') + '=='.slice(0, (4 - (headerB64.length % 4)) % 4)
        const decoded = Buffer.from(b64, 'base64').toString('utf8')
        return JSON.parse(decoded)
      } catch (e) {
        return null
      }
    }

    const header = idToken ? decodeJwtHeader(idToken) : null

    // Return both idToken and accessToken when available; prefer idToken for Authorization but provide opaque access token in X-Access-Token header
    return NextResponse.json({ idToken: idToken ?? null, accessToken: opaqueAccessToken ?? null, alg: header?.alg ?? null })
  } catch (error) {
    console.error('Error fetching access token:', error)
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 })
  }
}
