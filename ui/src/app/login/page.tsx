import { signIn } from '@/auth';

export default function LoginPage() {
  return (
    <div>
      <section className="bg-hero-bg">
        <div className="mx-auto max-w-md px-6 py-24">
          <p className="text-center text-xs font-medium uppercase tracking-[0.2em] text-primary">
            Authentication
          </p>
          <h1 className="mt-3 text-center text-3xl font-bold tracking-tight">
            Sign in to HealthOyster
          </h1>
          <p className="mt-2 text-center text-sm text-muted">
            Access the compliance dashboard, manage agents, and view audit logs.
          </p>

          <div className="mt-10 rounded-xl border border-border/60 bg-card p-8 space-y-6">
            <form
              action={async () => {
                'use server';
                await signIn('google', { redirectTo: '/dashboard' });
              }}
            >
              <button
                type="submit"
                className="flex w-full items-center justify-center gap-3 rounded-lg bg-primary px-5 py-3 text-sm font-medium text-white transition-colors hover:bg-primary-dark"
              >
                <svg className="h-4 w-4" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 01-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" />
                  <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
                  <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
                  <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
                </svg>
                Continue with Google
              </button>
            </form>

            {process.env.DEV_LOGIN !== 'false' && (
              <>
                <div className="relative">
                  <div className="absolute inset-0 flex items-center">
                    <div className="w-full border-t border-border/60" />
                  </div>
                  <div className="relative flex justify-center text-[11px]">
                    <span className="bg-card px-2 text-muted-light">admin access</span>
                  </div>
                </div>

                <form
                  action={async (formData: FormData) => {
                    'use server';
                    await signIn('credentials', {
                      username: formData.get('username'),
                      password: formData.get('password'),
                      redirectTo: '/dashboard',
                    });
                  }}
                  className="space-y-3"
                >
                  <input
                    name="username"
                    placeholder="Username"
                    className="w-full rounded-lg border border-border/60 bg-background px-3 py-2 text-sm outline-none focus:border-primary"
                  />
                  <input
                    name="password"
                    type="password"
                    placeholder="Password"
                    className="w-full rounded-lg border border-border/60 bg-background px-3 py-2 text-sm outline-none focus:border-primary"
                  />
                  <button
                    type="submit"
                    className="w-full rounded-lg border border-border/60 px-5 py-2.5 text-sm font-medium transition-colors hover:bg-muted/10"
                  >
                    Sign in with dev credentials
                  </button>
                </form>
              </>
            )}

            <p className="text-center text-[11px] text-muted-light">
              HealthOyster uses Google OAuth for authentication.
              No passwords are stored.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
