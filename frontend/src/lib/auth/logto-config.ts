/**
 * LogTo authentication configuration.
 *
 * This file configures the LogTo SDK for Next.js with:
 * - App credentials from environment variables
 * - Base URL and callback routes
 * - Required user scopes and resources
 */

import { LogtoConfig } from '@logto/next'

const LOGTO_ENDPOINT = (process.env.NEXT_PUBLIC_LOGTO_ENDPOINT || '').replace(/\/+$/, '')
if (!LOGTO_ENDPOINT) {
  throw new Error('NEXT_PUBLIC_LOGTO_ENDPOINT is not set')
}

if (!process.env.NEXT_PUBLIC_LOGTO_APP_ID) {
  throw new Error('NEXT_PUBLIC_LOGTO_APP_ID is not set')
}

if (!process.env.LOGTO_APP_SECRET) {
  throw new Error('LOGTO_APP_SECRET is not set')
}

if (!process.env.LOGTO_COOKIE_SECRET) {
  throw new Error('LOGTO_COOKIE_SECRET is not set')
}

export const logtoConfig: LogtoConfig = {
  appId: process.env.NEXT_PUBLIC_LOGTO_APP_ID!,
  appSecret: process.env.LOGTO_APP_SECRET!,
  endpoint: LOGTO_ENDPOINT,

  // Base URL for the Next.js app
  baseUrl: process.env.NEXT_PUBLIC_BASE_URL || 'http://localhost:3000',

  // Cookie secret for session encryption
  cookieSecret: process.env.LOGTO_COOKIE_SECRET!,

  // Cookie configuration
  cookieSecure: process.env.NODE_ENV === 'production',

  // Required scopes
  scopes: [
    'openid',
    'profile',
    'email',
    'offline_access', // For refresh tokens
  ],

  // Resources (API identifiers that require access tokens)
  resources: [],
}
