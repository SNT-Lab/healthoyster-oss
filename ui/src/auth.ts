import NextAuth from 'next-auth';
import Google from 'next-auth/providers/google';
import Credentials from 'next-auth/providers/credentials';

export const { handlers, signIn, signOut, auth } = NextAuth({
  trustHost: true,
  providers: [
    Google({
      clientId: process.env.GOOGLE_CLIENT_ID!,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET!,
    }),
    Credentials({
      credentials: {
        username: { label: 'Username' },
        password: { label: 'Password', type: 'password' },
      },
      async authorize(credentials) {
        if (!credentials?.username || !credentials?.password) return null;

        // Check admin credentials via the backend API (supports DB-stored overrides)
        const apiUrl = process.env.API_URL || 'http://localhost:8000';
        try {
          const res = await fetch(`${apiUrl}/api/v1/settings/admin/verify`, {
            method: 'POST',
            headers: { 'content-type': 'application/json' },
            body: JSON.stringify({
              username: credentials.username,
              password: credentials.password,
            }),
          });
          if (res.ok) {
            return {
              id: 'admin',
              name: 'Admin',
              email: 'admin@healthoyster.internal',
              isAdmin: true,
            };
          }
          // 401 = API is up and explicitly rejected credentials — do not fall through
          if (res.status === 401) return null;
          // Other errors (5xx etc.) fall through to env-var backup below
        } catch {
          // API unreachable (cold start, local dev without API); fall through to env-var check
        }

        // Fallback: env-var credentials (works even when API is cold)
        const devUser = process.env.DEV_USERNAME ?? 'admin';
        const devPass = process.env.DEV_PASSWORD ?? 'admin';
        if (
          process.env.DEV_LOGIN !== 'false' &&
          credentials.username === devUser &&
          credentials.password === devPass
        ) {
          return {
            id: 'dev',
            name: 'Admin',
            email: 'admin@healthoyster.internal',
            isAdmin: true,
          };
        }
        return null;
      },
    }),
  ],
  pages: {
    signIn: '/login',
  },
  callbacks: {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    async signIn({ user, account }: any) {
      if (account?.provider !== 'google') return true;
      const email = user.email;
      if (!email) return false;
      try {
        const apiUrl = process.env.API_URL || 'http://localhost:8000';
        const res = await fetch(`${apiUrl}/api/v1/settings/allowed-emails`);
        if (!res.ok) return true;
        const data = await res.json() as { emails: { email: string }[]; allowlist_active: boolean };
        if (!data.allowlist_active) return true;
        return data.emails.some((e) => e.email === email);
      } catch {
        return true;
      }
    },
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    jwt({ token, user }: any) {
      if (user) {
        token.isAdmin = user.isAdmin ?? false;
      }
      return token;
    },
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    session({ session, token }: any) {
      if (session?.user) {
        session.user.isAdmin = token.isAdmin ?? false;
      }
      return session;
    },
    authorized({ auth: session, request: { nextUrl } }) {
      const isLoggedIn = !!session?.user;
      const path = nextUrl.pathname;

      // Let the login page through; redirect already-authed users away from it
      if (path === '/login') {
        if (isLoggedIn) return Response.redirect(new URL('/dashboard', nextUrl));
        return true;
      }

      // API proxy calls return JSON — return 401 instead of HTML redirect
      if (path.startsWith('/api/proxy/')) {
        if (!isLoggedIn) return new Response('Unauthorized', { status: 401 });
        return true;
      }

      // All other routes require authentication
      if (!isLoggedIn) {
        return Response.redirect(new URL('/login', nextUrl));
      }

      return true;
    },
  },
});
