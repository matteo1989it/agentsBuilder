import { NextAuthOptions } from 'next-auth'
import LogtoProvider from 'next-auth/providers/oauth'

// Ensure required env vars exist at runtime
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
if (!process.env.NEXTAUTH_SECRET) {
  throw new Error('NEXTAUTH_SECRET is not set')
}

export const authOptions: NextAuthOptions = {
  providers: [
    // Custom OIDC via OAuth provider config (mirrors bang-analytics mapping)
    {
      id: 'logto',
      name: 'Logto',
      type: 'oauth',
      // Normalize base URL to avoid `//oidc` which some Logto deployments 404
      wellKnown: `${LOGTO_ENDPOINT}/oidc/.well-known/openid-configuration`,
      issuer: LOGTO_ENDPOINT,
      authorization: {
        params: {
          scope: 'openid offline_access profile email roles custom_data',
        },
      },
      clientId: process.env.NEXT_PUBLIC_LOGTO_APP_ID!,
      clientSecret: process.env.LOGTO_APP_SECRET!,
      // Ensure id_token algorithm compatibility
      client: {
        id_token_signed_response_alg: 'ES384',
      },
      // Map profile claims to a normalized user object
      profile(profile: any) {
        return {
          id: profile.sub,
          name: profile.name ?? profile.username,
          email: profile.email,
          image: profile.picture,
          customData: profile.custom_data || profile.customData || null,
          roles: (profile.roles ?? [])
            .map((role: string) => {
              if (role === 'admin') return 'administrator'
              if (role.startsWith('partner:')) return role.split(':')[1]
              return null
            })
            .filter((r: string | null): r is string => r !== null),
        }
      },
    } as any,
  ],

  callbacks: {
    async jwt({ token, user, account }: any) {
      // On initial sign in, persist relevant info
      if (account) {
        token.id = token.id ?? user?.id
        token.roles = token.roles ?? (user as any)?.roles
        token.idToken = account.id_token ?? null
        token.accessToken = account.access_token ?? null
      }
      return token
    },
    async session({ session, token }: any) {
      if (session.user) {
        session.user.id = token.id as string
        session.user.roles = token.roles as string[]
        // expose tokens for server-side token endpoint
        session.idToken = token.idToken ?? null
        session.accessToken = token.accessToken ?? null
      }
      return session
    },
  },

  secret: process.env.NEXTAUTH_SECRET!,
}

export default authOptions
