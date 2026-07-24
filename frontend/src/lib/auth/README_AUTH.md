# Authentication configuration (NextAuth + Logto)

Environment variables required:

- NEXT_PUBLIC_LOGTO_ENDPOINT - your Logto instance base URL (e.g. https://idp.example.com)
- NEXT_PUBLIC_LOGTO_APP_ID - Logto client/app id (public)
- LOGTO_APP_SECRET - Logto client secret (server-side only)
- NEXTAUTH_SECRET - secret used by NextAuth for signing JWTs

Notes:
- Sign-in is available at `/api/auth/signin/logto` and sign-out at `/api/auth/signout` (handled by NextAuth).
- The legacy custom Logto catch-all route has been removed to avoid dynamic slug conflicts; NextAuth is now the supported auth entrypoint.
- The `/api/auth/access-token` endpoint will prefer tokens from the NextAuth session. If not available, it falls back to a legacy Logto cookie if present.
