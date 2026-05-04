import { serverApi } from '@/lib/api';
import Badge from '@/components/ui/Badge';
import Link from 'next/link';

export const dynamic = 'force-dynamic';

const HEARTBEAT_STALE_MS = 2 * 60 * 1000; // 2 minutes

function agentStatus(agent: { is_active: boolean; last_heartbeat: string | null }) {
  if (!agent.is_active) return 'inactive';
  if (!agent.last_heartbeat) return 'active';
  const age = Date.now() - new Date(agent.last_heartbeat).getTime();
  return age < HEARTBEAT_STALE_MS ? 'active' : 'stale';
}

export default async function AgentsPage() {
  let agents: Awaited<ReturnType<typeof serverApi.listAgents>> = [];

  try {
    agents = await serverApi.listAgents();
  } catch {
    // Backend may be unreachable
  }

  return (
    <div>
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-primary">Management</p>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">Agents</h1>
          <p className="mt-2 max-w-lg text-sm text-muted">
            Registered agent plugins. All agents share a sandboxed agent-runner container
            with per-agent policies and Ed25519 keypairs.
          </p>
          <div className="mt-6">
            <Link
              href="/agents/create"
              className="rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-dark"
            >
              Create Agent
            </Link>
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-6 py-12">
        {agents.length === 0 ? (
          <div className="rounded-xl border border-border/60 bg-card py-16 text-center">
            <p className="text-sm text-muted">
              No agents registered. Start the backend with{' '}
              <code className="font-mono text-primary">docker compose up</code>{' '}
              to auto-discover agents.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {agents.map((agent) => {
              const status = agentStatus(agent);
              return (
                <Link key={agent.name} href={`/agents/${agent.name}`}>
                  <div className="rounded-xl border border-border/60 bg-card p-6 transition-all hover:border-border hover:shadow-sm">
                    <div className="flex items-start justify-between gap-4">
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2">
                          <h2 className="text-sm font-semibold">{agent.name}</h2>
                          <Badge variant={status === 'active' ? 'healthy' : status === 'stale' ? 'degraded' : 'error'}>
                            {status}
                          </Badge>
                          {agent.mode === 'demo' && (
                            <span className="inline-flex items-center rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-medium text-amber-700 dark:bg-amber-950/40 dark:text-amber-400">
                              demo
                            </span>
                          )}
                          <span className="text-[10px] font-mono text-muted-light">v{agent.version}</span>
                        </div>
                        <p className="mt-2 text-xs leading-relaxed text-muted line-clamp-2">
                          {agent.description || 'No description available.'}
                        </p>
                        <div className="mt-3 flex items-center gap-4 text-[11px] text-muted-light">
                          {agent.last_heartbeat && (
                            <span>
                              Last heartbeat: {new Date(agent.last_heartbeat).toLocaleString()}
                            </span>
                          )}
                        </div>
                      </div>
                      {agent.skills.length > 0 && (
                        <div className="hidden shrink-0 gap-1 md:flex">
                          {agent.skills.slice(0, 4).map((skill) => (
                            <Badge key={skill}>{skill}</Badge>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
