import { auth } from '@/auth';
import { serverApi } from '@/lib/api';
import AdminCredentialsForm from '@/components/settings/AdminCredentialsForm';
import AllowedEmailsManager from '@/components/settings/AllowedEmailsManager';

export const dynamic = 'force-dynamic';

export default async function SettingsPage() {
  const session = await auth();
  const isAdmin = (session?.user as { isAdmin?: boolean } | undefined)?.isAdmin ?? false;

  let health = { status: 'unknown', service: 'healthoyster-api', version: '0.1.0' };
  let allowedEmails: {
    emails: { id: string; email: string; added_by: string | null; created_at: string }[];
    total: number;
    allowlist_active: boolean;
  } = { emails: [], total: 0, allowlist_active: false };

  try {
    health = await serverApi.health();
  } catch {
    // Backend may be unreachable
  }

  if (isAdmin) {
    try {
      allowedEmails = await serverApi.listAllowedEmails();
    } catch {
      // Backend may be unreachable
    }
  }

  const configItems = [
    { label: 'API URL (client)', value: process.env.NEXT_PUBLIC_API_URL || 'not set (proxy active)', mono: true },
    { label: 'API URL (server)', value: process.env.API_URL || 'not set', mono: true },
    { label: 'API Status', value: health.status, mono: false },
    { label: 'API Version', value: health.version, mono: true },
    { label: 'Auth Provider', value: 'Google OAuth 2.0 + Admin credentials', mono: false },
    { label: 'NextAuth URL', value: process.env.NEXTAUTH_URL || 'not set', mono: true },
  ];

  const sandboxDefaults = [
    { label: 'Container Runtime', value: 'Docker (gVisor in production)' },
    { label: 'Filesystem', value: 'Read-only' },
    { label: 'Capabilities', value: 'All dropped' },
    { label: 'Privilege Escalation', value: 'Disabled (no-new-privileges)' },
    { label: 'Memory Limit', value: '512 MB' },
    { label: 'CPU Limit', value: '0.5 cores' },
    { label: 'Network', value: 'Internal only (no host-exposed ports)' },
  ];

  return (
    <div>
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-primary">Configuration</p>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">Settings</h1>
          <p className="mt-2 text-sm text-muted">
            Environment configuration, access control, and sandbox defaults.
            {isAdmin && <span className="ml-2 rounded-full bg-primary/10 px-2 py-0.5 text-[10px] font-medium text-primary">admin</span>}
          </p>
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-6 py-12 space-y-8">
        {/* Admin-only sections */}
        {isAdmin ? (
          <>
            <AllowedEmailsManager
              initialEmails={allowedEmails.emails}
              allowlistActive={allowedEmails.allowlist_active}
            />
            <AdminCredentialsForm />
          </>
        ) : (
          <div className="rounded-xl border border-border/60 bg-card p-8">
            <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Access Control</h2>
            <p className="mt-3 text-xs text-muted">
              Allowed Google Accounts and admin credentials management are only accessible to the admin account.
            </p>
          </div>
        )}

        {/* Environment Config */}
        <div className="rounded-xl border border-border/60 bg-card p-8">
          <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Environment</h2>
          <div className="mt-6 space-y-3">
            {configItems.map(({ label, value, mono }) => (
              <div key={label} className="flex items-center justify-between rounded-lg bg-background-alt px-4 py-3">
                <span className="text-xs font-medium">{label}</span>
                <span className={`text-xs ${mono ? 'font-mono' : ''} text-muted`}>{value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Sandbox Defaults */}
        <div className="rounded-xl border border-border/60 bg-card p-8">
          <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Agent Sandbox Defaults</h2>
          <p className="mt-2 text-xs text-muted">
            All agents share a single agent-runner container. Sandbox settings below reflect container-level isolation —
            not per-agent Docker containers.
          </p>
          <div className="mt-6 space-y-3">
            {sandboxDefaults.map(({ label, value }) => (
              <div key={label} className="flex items-center justify-between rounded-lg bg-background-alt px-4 py-3">
                <span className="text-xs font-medium">{label}</span>
                <span className="text-xs text-muted">{value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Compliance */}
        <div className="rounded-xl border border-border/60 bg-card p-8">
          <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Compliance Configuration</h2>
          <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="rounded-lg bg-background-alt p-4">
              <p className="text-[11px] font-medium uppercase tracking-widest text-muted-light">Audit Signing</p>
              <p className="mt-2 text-xs font-medium">Ed25519</p>
              <p className="mt-1 text-[11px] text-muted">Per-agent keypairs, auto-generated on init</p>
            </div>
            <div className="rounded-lg bg-background-alt p-4">
              <p className="text-[11px] font-medium uppercase tracking-widest text-muted-light">Content Hashing</p>
              <p className="mt-2 text-xs font-medium">SHA-256</p>
              <p className="mt-1 text-[11px] text-muted">All audit entries are hash-chained</p>
            </div>
            <div className="rounded-lg bg-background-alt p-4">
              <p className="text-[11px] font-medium uppercase tracking-widest text-muted-light">Policy Engine</p>
              <p className="mt-2 text-xs font-medium">YAML-based</p>
              <p className="mt-1 text-[11px] text-muted">Global floor with per-agent narrowing</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
