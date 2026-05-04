import { serverApi } from '@/lib/api';
import Badge from '@/components/ui/Badge';
import Link from 'next/link';

export const dynamic = 'force-dynamic';

export default async function DashboardPage() {
  let health = { status: 'unknown', service: 'healthoyster-api', version: '0.1.0' };
  let agents: Awaited<ReturnType<typeof serverApi.listAgents>> = [];
  let auditLogs: Awaited<ReturnType<typeof serverApi.listAuditLogs>> = [];

  try {
    [health, agents, auditLogs] = await Promise.all([
      serverApi.health(),
      serverApi.listAgents(),
      serverApi.listAuditLogs({ limit: 10 }),
    ]);
  } catch {
    // Backend may be unreachable during development
  }

  const activeAgents = agents.filter((a) => a.is_active).length;
  const compliantLogs = auditLogs.filter((l) => l.verdict === 'allow').length;
  const violationLogs = auditLogs.filter((l) => l.verdict !== 'allow').length;

  const stats = [
    { label: 'Total Agents', value: agents.length, sub: `${activeAgents} active` },
    { label: 'Audit Entries', value: auditLogs.length, sub: 'recent' },
    { label: 'Compliant', value: compliantLogs, sub: 'allowed' },
    { label: 'Violations', value: violationLogs, sub: 'denied' },
  ];

  return (
    <div>
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-primary">Overview</p>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">Dashboard</h1>
          <p className="mt-2 text-sm text-muted">Platform health and compliance status at a glance.</p>
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-6 py-12 space-y-8">
        {/* Stats grid */}
        <div className="grid gap-px overflow-hidden rounded-2xl border border-border/60 bg-border/60 grid-cols-2 md:grid-cols-4">
          {stats.map(({ label, value, sub }) => (
            <div key={label} className="bg-card p-6 text-center">
              <p className="text-2xl font-bold text-primary">{value}</p>
              <p className="mt-0.5 text-xs font-medium">{label}</p>
              <p className="text-[10px] text-muted-light">{sub}</p>
            </div>
          ))}
        </div>

        {/* System Health */}
        <div className="rounded-xl border border-border/60 bg-card p-8">
          <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">System Health</h2>
          <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="flex items-center justify-between rounded-lg bg-background-alt px-4 py-3">
              <span className="text-xs font-medium">API Gateway</span>
              <Badge variant={health.status === 'healthy' ? 'healthy' : 'error'}>
                {health.status}
              </Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg bg-background-alt px-4 py-3">
              <span className="text-xs font-medium">Version</span>
              <span className="text-xs font-mono text-muted">{health.version}</span>
            </div>
            <div className="flex items-center justify-between rounded-lg bg-background-alt px-4 py-3">
              <span className="text-xs font-medium">Active Agents</span>
              <Badge variant={activeAgents > 0 ? 'healthy' : 'degraded'}>
                {activeAgents} / {agents.length}
              </Badge>
            </div>
          </div>
        </div>

        {/* Recent Audit Logs */}
        <div className="rounded-xl border border-border/60 bg-card p-8">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Recent Audit Activity</h2>
            <Link href="/audit" className="text-xs text-primary hover:text-primary-dark">
              View all
            </Link>
          </div>
          {auditLogs.length === 0 ? (
            <div className="mt-6 rounded-lg bg-background-alt py-10 text-center">
              <p className="text-xs text-muted">No audit entries yet. Submit a task to generate audit logs.</p>
            </div>
          ) : (
            <div className="mt-6 space-y-2">
              {auditLogs.map((log) => (
                <div key={log.id} className="flex items-center justify-between rounded-lg bg-background-alt px-4 py-3">
                  <div className="flex items-center gap-3">
                    <Badge variant={log.verdict === 'allow' ? 'compliant' : 'violation'}>
                      {log.verdict}
                    </Badge>
                    <span className="text-xs font-medium">{log.action}</span>
                    <span className="text-[11px] text-muted-light">{log.source_agent}</span>
                  </div>
                  <span className="text-[11px] font-mono text-muted-light">
                    {new Date(log.timestamp).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Agent Summary */}
        <div className="rounded-xl border border-border/60 bg-card p-8">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Registered Agents</h2>
            <Link href="/agents" className="text-xs text-primary hover:text-primary-dark">
              Manage agents
            </Link>
          </div>
          {agents.length === 0 ? (
            <div className="mt-6 rounded-lg bg-background-alt py-10 text-center">
              <p className="text-xs text-muted">No agents registered. Start the backend to auto-discover agents.</p>
            </div>
          ) : (
            <div className="mt-6 space-y-2">
              {agents.map((agent) => (
                <Link key={agent.name} href={`/agents/${agent.name}`}>
                  <div className="flex items-center justify-between rounded-lg bg-background-alt px-4 py-3 transition-all hover:bg-card-hover">
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-medium">{agent.name}</span>
                      <Badge variant={agent.is_active ? 'healthy' : 'error'}>
                        {agent.is_active ? 'active' : 'inactive'}
                      </Badge>
                    </div>
                    <div className="flex items-center gap-2">
                      {agent.skills.slice(0, 3).map((skill) => (
                        <Badge key={skill}>{skill}</Badge>
                      ))}
                      <span className="text-[11px] text-muted-light">v{agent.version}</span>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
