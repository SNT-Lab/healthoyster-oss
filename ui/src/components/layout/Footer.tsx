import Link from 'next/link';

export default function Footer() {
  return (
    <footer className="border-t border-border/60 bg-background">
      <div className="mx-auto max-w-7xl px-6 py-12">
        <div className="grid gap-8 md:grid-cols-4">
          <div>
            <p className="text-sm font-semibold">HealthOyster</p>
            <p className="mt-2 text-xs leading-relaxed text-muted">
              Compliance-native agent orchestration for healthcare.
              HIPAA-ready sandboxed AI agents with tamper-evident audit trails.
            </p>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-widest text-muted">Platform</p>
            <div className="mt-3 flex flex-col gap-2">
              <Link href="/dashboard" className="text-xs text-muted hover:text-foreground">Dashboard</Link>
              <Link href="/tasks" className="text-xs text-muted hover:text-foreground">Tasks</Link>
              <Link href="/audit" className="text-xs text-muted hover:text-foreground">Audit Logs</Link>
              <Link href="/agents" className="text-xs text-muted hover:text-foreground">Agents</Link>
            </div>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-widest text-muted">Documentation</p>
            <div className="mt-3 flex flex-col gap-2">
              <a href="https://github.com/SNT-Lab/healthoyster-oss" target="_blank" rel="noopener noreferrer" className="text-xs text-muted hover:text-foreground">GitHub</a>
              <Link href="/settings" className="text-xs text-muted hover:text-foreground">Settings</Link>
            </div>
          </div>
          <div>
            <p className="text-xs font-medium uppercase tracking-widest text-muted">Compliance</p>
            <div className="mt-3 flex flex-col gap-2">
              <span className="text-xs text-muted">HIPAA Ready</span>
              <span className="text-xs text-muted">Ed25519 Signed Logs</span>
              <span className="text-xs text-muted">Policy Engine</span>
            </div>
          </div>
        </div>
        <div className="mt-10 border-t border-border/60 pt-6 text-center">
          <p className="text-[11px] text-muted-light">
            HealthOyster &mdash; Open-source compliance-native agent orchestration.
          </p>
        </div>
      </div>
    </footer>
  );
}
