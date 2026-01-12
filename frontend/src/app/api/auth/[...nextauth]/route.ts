import NextAuth from 'next-auth'
import authOptions from '@/lib/auth/nextauth-options'

// App Router catch-all for NextAuth (Logto provider configured in authOptions)
const handler = NextAuth(authOptions)

export { handler as GET, handler as POST }
