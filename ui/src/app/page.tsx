import Link from 'next/link';

const features = [
  {
    icon: (
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
        <rect x="2" y="5" width="12" height="9" rx="2" stroke="currentColor" strokeWidth="1.4" fill="none"/>
        <path d="M2 8h12" stroke="currentColor" strokeWidth="1.2"/>
        <path d="M5.5 5V3" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round"/>
        <path d="M10.5 5V3" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round"/>
      </svg>
    ),
    accent: { bg: '#fff7ed', fg: '#c2410c', border: '#fed7aa' },
    title: 'Sandboxed Agents',
    desc: 'Each agent runs in its own Docker container with read-only filesystem, dropped capabilities, and memory limits.',
  },
  {
    icon: (
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
        <path d="M8 1.5L2 4v4C2 11 4.5 13.8 8 15c3.5-1.2 6-4 6-7V4L8 1.5z" stroke="currentColor" strokeWidth="1.4" fill="none" strokeLinejoin="round"/>
        <path d="M5.5 8l2 2 3.5-3.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/>
      </svg>
    ),
    accent: { bg: '#fef2f2', fg: '#b91c1c', border: '#fecaca' },
    title: 'Compliance Agent',
    desc: 'Dedicated agent that documents all actions. SHA-256 hashed, Ed25519 signed, append-only audit logs.',
  },
  {
    icon: (
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
        <path d="M2 4.5h12M2 8h12M2 11.5h12" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round"/>
        <circle cx="5.5" cy="4.5" r="1.6" fill="currentColor"/>
        <circle cx="9.5" cy="8" r="1.6" fill="currentColor"/>
        <circle cx="6" cy="11.5" r="1.6" fill="currentColor"/>
      </svg>
    ),
    accent: { bg: '#fffbeb', fg: '#92400e', border: '#fde68a' },
    title: 'Policy Engine',
    desc: 'YAML-based policies define what each agent can access. Global floor with per-agent narrowing.',
  },
  {
    icon: (
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
        <circle cx="8" cy="3" r="1.8" stroke="currentColor" strokeWidth="1.3" fill="none"/>
        <circle cx="3" cy="12.5" r="1.8" stroke="currentColor" strokeWidth="1.3" fill="none"/>
        <circle cx="13" cy="12.5" r="1.8" stroke="currentColor" strokeWidth="1.3" fill="none"/>
        <path d="M7 4.5L4.5 11" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round"/>
        <path d="M9 4.5L11.5 11" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round"/>
        <path d="M4.8 12.5h6.4" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round"/>
      </svg>
    ),
    accent: { bg: '#f5f3ff', fg: '#6d28d9', border: '#ddd6fe' },
    title: 'LangGraph Orchestration',
    desc: 'Provable state-machine workflows. Every routing decision is auditable and deterministic.',
  },
  {
    icon: (
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
        <circle cx="8" cy="8" r="2" stroke="currentColor" strokeWidth="1.3" fill="none"/>
        <circle cx="2.5" cy="4" r="1.5" stroke="currentColor" strokeWidth="1.2" fill="none"/>
        <circle cx="13.5" cy="4" r="1.5" stroke="currentColor" strokeWidth="1.2" fill="none"/>
        <circle cx="2.5" cy="12" r="1.5" stroke="currentColor" strokeWidth="1.2" fill="none"/>
        <circle cx="13.5" cy="12" r="1.5" stroke="currentColor" strokeWidth="1.2" fill="none"/>
        <path d="M4 4.5L6.5 7M9.5 7l2.5-2.5M4 11.5l2.5-2.5M9.5 9l2.5 2.5" stroke="currentColor" strokeWidth="1" strokeLinecap="round"/>
      </svg>
    ),
    accent: { bg: '#eff6ff', fg: '#1d4ed8', border: '#bfdbfe' },
    title: 'A2A + MCP Protocols',
    desc: 'Agent-to-Agent protocol for internal comms. Model Context Protocol for secure external tool calls.',
  },
  {
    icon: (
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
        <path d="M1 8s3-5.5 7-5.5S15 8 15 8s-3 5.5-7 5.5S1 8 1 8z" stroke="currentColor" strokeWidth="1.3" fill="none" strokeLinejoin="round"/>
        <circle cx="8" cy="8" r="2.2" stroke="currentColor" strokeWidth="1.3" fill="none"/>
      </svg>
    ),
    accent: { bg: '#ecfdf5', fg: '#065f46', border: '#a7f3d0' },
    title: 'OpenTelemetry',
    desc: 'Distributed traces across the full request lifecycle. Debug locally, export to any backend in production.',
  },
];

const steps = [
  { n: '01', title: 'Deploy', desc: 'Run docker compose up. The init container generates Ed25519 keys, runs migrations, and seeds default policies.' },
  { n: '02', title: 'Discover', desc: 'The agent runner auto-discovers all agent plugins, loads their LangGraph workflows, and registers them with the orchestrator.' },
  { n: '03', title: 'Submit', desc: 'Send a task through the API gateway. The orchestrator routes it to the right agent based on skill matching.' },
  { n: '04', title: 'Execute', desc: 'The agent processes the task inside its sandboxed container. No direct external access — everything goes through the orchestrator.' },
  { n: '05', title: 'Audit', desc: 'The compliance agent logs every action with SHA-256 hashes and Ed25519 signatures. Tamper-evident by design.' },
  { n: '06', title: 'Verify', desc: 'Query the audit trail anytime. Verify signature integrity, inspect policy decisions, and export compliance reports.' },
];

export default function HomePage() {
  return (
    <div>
      {/* ── Hero ── */}
      <section className="relative overflow-hidden" style={{ background: '#fff7ed' }}>
        {/* Gradient orbs */}
        <div className="pointer-events-none absolute inset-0" aria-hidden="true">
          <div style={{ position: 'absolute', top: '-15%', left: '-8%', width: '650px', height: '650px', borderRadius: '50%', background: 'radial-gradient(circle, rgba(194,65,12,0.13) 0%, transparent 65%)' }} />
          <div style={{ position: 'absolute', top: '5%', right: '-12%', width: '500px', height: '500px', borderRadius: '50%', background: 'radial-gradient(circle, rgba(251,146,60,0.10) 0%, transparent 65%)' }} />
          <div style={{ position: 'absolute', bottom: '-10%', left: '30%', width: '400px', height: '400px', borderRadius: '50%', background: 'radial-gradient(circle, rgba(234,88,12,0.07) 0%, transparent 65%)' }} />
        </div>

        <div className="relative mx-auto grid max-w-7xl gap-16 px-6 py-24 lg:grid-cols-2 lg:items-center lg:py-36">
          {/* Left */}
          <div>
            {/* Logo mark */}
            <div className="mb-7 inline-flex h-14 w-14 items-center justify-center rounded-2xl border-2" style={{ borderColor: 'rgba(194,65,12,0.25)', background: 'rgba(194,65,12,0.08)' }}>
              <svg width="28" height="28" viewBox="0 0 20 20" fill="none" aria-hidden="true" style={{ color: '#c2410c' }}>
                <path d="M10 1.5 C7.5 1.5 5 2.8 3.5 5 C2 7.2 2 10 3 12.5 C4 15 6 16.8 9 17.5 C9.5 17.6 10 17.7 10 17.7 C10 17.7 10.5 17.6 11 17.5 C14 16.8 16 15 17 12.5 C18 10 18 7.2 16.5 5 C15 2.8 12.5 1.5 10 1.5 Z" stroke="currentColor" strokeWidth="1.3" fill="none" strokeLinejoin="round"/>
                <path d="M10 2 Q7.2 6.5 6.5 13" stroke="currentColor" strokeWidth="0.75" fill="none" strokeLinecap="round" opacity="0.5"/>
                <path d="M10 2 Q9 7.5 8.8 14.5" stroke="currentColor" strokeWidth="0.75" fill="none" strokeLinecap="round" opacity="0.5"/>
                <path d="M10 2 Q11 7.5 11.2 14.5" stroke="currentColor" strokeWidth="0.75" fill="none" strokeLinecap="round" opacity="0.5"/>
                <path d="M10 2 Q12.8 6.5 13.5 13" stroke="currentColor" strokeWidth="0.75" fill="none" strokeLinecap="round" opacity="0.5"/>
                <circle cx="10" cy="2" r="1.1" fill="currentColor" opacity="0.65"/>
              </svg>
            </div>

            <p className="text-xs font-semibold uppercase tracking-[0.22em]" style={{ color: '#c2410c' }}>
              Compliance-Native Orchestration
            </p>

            <h1 className="mt-4 text-5xl font-bold leading-[1.1] tracking-tight lg:text-6xl">
              <span style={{
                background: 'linear-gradient(135deg, #9a3412 0%, #c2410c 40%, #ea580c 75%, #f97316 100%)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
                backgroundClip: 'text',
              }}>
                HIPAA-ready
              </span>
              <br />
              AI agents,
              <br />
              <span className="text-foreground">orchestrated safely</span>
            </h1>

            <p className="mt-6 max-w-md text-base leading-relaxed text-muted">
              Sandboxed agent orchestration for healthcare. Every action is
              policy-checked, cryptographically signed, and audit-logged.
              Deploy locally or to the cloud with one command.
            </p>

            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                href="/dashboard"
                className="rounded-xl px-6 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:opacity-90 hover:shadow-md"
                style={{ background: 'linear-gradient(135deg, #c2410c, #ea580c)' }}
              >
                Open Dashboard
              </Link>
              <a
                href="https://github.com/SNT-Lab/healthoyster-oss"
                target="_blank"
                rel="noopener noreferrer"
                className="rounded-xl border px-6 py-3 text-sm font-semibold text-foreground transition-colors hover:bg-card"
                style={{ borderColor: 'rgba(194,65,12,0.25)', background: 'rgba(255,255,255,0.7)' }}
              >
                View on GitHub
              </a>
            </div>

            {/* Trust badges */}
            <div className="mt-8 flex flex-wrap gap-x-5 gap-y-2">
              {['Open source', 'HIPAA-ready', 'Docker-native', 'Ed25519 signed'].map((badge) => (
                <span key={badge} className="flex items-center gap-1.5 text-xs text-muted">
                  <span className="h-1.5 w-1.5 rounded-full" style={{ background: '#c2410c', opacity: 0.6 }} />
                  {badge}
                </span>
              ))}
            </div>
          </div>

          {/* Right — premium card */}
          <div className="rounded-2xl overflow-hidden shadow-xl" style={{ border: '1px solid rgba(194,65,12,0.18)', background: 'white' }}>
            {/* Card header bar */}
            <div className="flex items-center gap-2 px-5 py-3" style={{ background: 'linear-gradient(135deg, #9a3412, #c2410c)', borderBottom: '1px solid rgba(194,65,12,0.2)' }}>
              <div className="h-2.5 w-2.5 rounded-full bg-white opacity-30" />
              <div className="h-2.5 w-2.5 rounded-full bg-white opacity-30" />
              <div className="h-2.5 w-2.5 rounded-full bg-white opacity-30" />
              <span className="ml-2 text-[11px] font-medium text-white opacity-60 tracking-wide">healthoyster</span>
            </div>

            {/* Architecture diagram */}
            <div className="px-8 pt-8 pb-4 flex justify-center" style={{ background: '#fafaf9' }}>
              <svg width="280" height="158" viewBox="0 0 280 158" fill="none" aria-hidden="true">
                {/* API Gateway */}
                <rect x="90" y="6" width="100" height="34" rx="8" fill="rgba(194,65,12,0.13)" stroke="#c2410c" strokeWidth="1.4"/>
                <text x="140" y="27" textAnchor="middle" fontSize="9.5" fill="#c2410c" fontWeight="600" fontFamily="inherit">API Gateway</text>

                {/* Vertical connector */}
                <line x1="140" y1="40" x2="140" y2="62" stroke="#c2410c" strokeWidth="1.2" strokeDasharray="3 2" opacity="0.45"/>

                {/* Orchestrator */}
                <rect x="90" y="62" width="100" height="34" rx="8" fill="rgba(120,113,108,0.07)" stroke="rgba(120,113,108,0.3)" strokeWidth="1.2"/>
                <text x="140" y="83" textAnchor="middle" fontSize="9.5" fill="#78716c" fontFamily="inherit">Orchestrator</text>

                {/* Fan connectors */}
                <line x1="140" y1="96" x2="44" y2="118" stroke="#78716c" strokeWidth="1" strokeDasharray="3 2" opacity="0.3"/>
                <line x1="140" y1="96" x2="140" y2="118" stroke="#78716c" strokeWidth="1" strokeDasharray="3 2" opacity="0.3"/>
                <line x1="140" y1="96" x2="236" y2="118" stroke="#78716c" strokeWidth="1" strokeDasharray="3 2" opacity="0.3"/>

                {/* Agent nodes */}
                <rect x="4"   y="118" width="80" height="30" rx="7" fill="rgba(194,65,12,0.07)" stroke="rgba(194,65,12,0.3)" strokeWidth="1"/>
                <text x="44"  y="137" textAnchor="middle" fontSize="9" fill="#c2410c" fontFamily="inherit" opacity="0.85">Agent 1</text>

                <rect x="100" y="118" width="80" height="30" rx="7" fill="rgba(194,65,12,0.07)" stroke="rgba(194,65,12,0.3)" strokeWidth="1"/>
                <text x="140" y="137" textAnchor="middle" fontSize="9" fill="#c2410c" fontFamily="inherit" opacity="0.85">Agent 2</text>

                <rect x="196" y="118" width="80" height="30" rx="7" fill="rgba(194,65,12,0.07)" stroke="rgba(194,65,12,0.3)" strokeWidth="1"/>
                <text x="236" y="137" textAnchor="middle" fontSize="9" fill="#c2410c" fontFamily="inherit" opacity="0.85">Agent N</text>

                {/* Compliance agent — hovers to the side */}
                <line x1="190" y1="79" x2="208" y2="79" stroke="#b91c1c" strokeWidth="1" strokeDasharray="3 2" opacity="0.4"/>
                <rect x="208" y="62" width="68" height="34" rx="8" fill="rgba(185,28,28,0.09)" stroke="#b91c1c" strokeWidth="1.2"/>
                <text x="242" y="77" textAnchor="middle" fontSize="8.5" fill="#b91c1c" fontFamily="inherit" fontWeight="600" opacity="0.9">Compliance</text>
                <text x="242" y="88" textAnchor="middle" fontSize="8.5" fill="#b91c1c" fontFamily="inherit" opacity="0.9">Agent</text>
              </svg>
            </div>

            {/* Terminal log */}
            <div className="mx-5 mb-5 rounded-xl overflow-hidden" style={{ background: '#1c1917', border: '1px solid rgba(255,255,255,0.06)' }}>
              <div className="px-4 pt-3 pb-2 space-y-1.5 font-mono text-[11px] leading-relaxed">
                {[
                  { color: '#4ade80', text: '✓ postgres healthy' },
                  { color: '#4ade80', text: '✓ redis ready' },
                  { color: '#4ade80', text: '✓ compliance agent started' },
                  { color: '#4ade80', text: '✓ agent runner ready  (3 agents)' },
                  { color: '#fb923c', text: '→ task/analyze-patient submitted' },
                  { color: '#4ade80', text: '✓ policy check passed' },
                  { color: '#93c5fd', text: '✓ audit log signed  (Ed25519)' },
                  { color: '#4ade80', text: '✓ task completed in 1.2s' },
                ].map(({ color, text }) => (
                  <p key={text} style={{ color }}>{text}</p>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── Features ── */}
      <section className="bg-background">
        <div className="mx-auto max-w-7xl px-6 py-24">
          <div className="text-center mb-14">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-muted">
              Platform capabilities
            </p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight">
              Everything you need for compliant AI
            </h2>
            <p className="mt-3 text-sm text-muted max-w-lg mx-auto">
              Purpose-built for healthcare. Every layer enforces compliance so your agents can focus on care.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {features.map(({ icon, accent, title, desc }) => (
              <div
                key={title}
                className="rounded-2xl p-6 transition-shadow hover:shadow-md"
                style={{ background: 'white', border: `1px solid ${accent.border}` }}
              >
                <div className="mb-4 flex h-9 w-9 items-center justify-center rounded-xl" style={{ background: accent.bg, color: accent.fg, border: `1px solid ${accent.border}` }}>
                  {icon}
                </div>
                <h3 className="text-sm font-semibold">{title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-muted">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Architecture ── */}
      <section style={{ background: '#f5f5f4' }}>
        <div className="mx-auto grid max-w-7xl gap-16 px-6 py-24 lg:grid-cols-2 lg:items-center">
          <div className="rounded-2xl border border-border/60 bg-card p-8">
            <p className="text-[11px] font-semibold uppercase tracking-widest" style={{ color: '#c2410c' }}>Architecture</p>
            <div className="mt-4 space-y-2 font-mono text-xs text-muted">
              <p>┌─────────────────────────────────┐</p>
              <p>│ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;API Gateway&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│ ← single entry point</p>
              <p>├─────────────────────────────────┤</p>
              <p>│ &nbsp;&nbsp;&nbsp;LangGraph Orchestrator&nbsp;&nbsp;&nbsp;&nbsp;│</p>
              <p>├──────────┬──────────┬───────────┤</p>
              <p>│ Agent 1&nbsp;&nbsp;│ Agent 2&nbsp;&nbsp;│ Agent N&nbsp;&nbsp;&nbsp;│ ← sandboxed</p>
              <p>├──────────┴──────────┴───────────┤</p>
              <p>│ &nbsp;&nbsp;&nbsp;&nbsp;Compliance Agent&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│ ← audit + policy</p>
              <p>└─────────────────────────────────┘</p>
            </div>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.22em]" style={{ color: '#c2410c' }}>
              Security First
            </p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight">
              Defense in depth
            </h2>
            <p className="mt-4 text-sm leading-relaxed text-muted">
              All external traffic enters through a single API gateway. Agents
              have no host-exposed ports. The compliance agent operates with
              INSERT-only database access. Every state transition is
              cryptographically signed.
            </p>
            <p className="mt-4 text-sm leading-relaxed text-muted">
              MCP calls from external tools require API key authentication plus
              optional HMAC-SHA256 signatures before reaching the orchestrator.
            </p>
          </div>
        </div>
      </section>

      {/* ── How it works ── */}
      <section className="bg-background">
        <div className="mx-auto max-w-3xl px-6 py-24">
          <div className="text-center mb-14">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-muted">
              How it works
            </p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight">
              From deployment to audit
            </h2>
          </div>
          <div>
            {steps.map(({ n, title, desc }, i) => (
              <div key={n} className={`flex items-start gap-8 py-6 ${i < steps.length - 1 ? 'border-b border-border/60' : ''}`}>
                <span
                  className="shrink-0 text-3xl font-extralight tabular-nums"
                  style={{ color: '#c2410c', opacity: 0.3 }}
                >
                  {n}
                </span>
                <div>
                  <h3 className="text-sm font-semibold">{title}</h3>
                  <p className="mt-1 text-xs leading-relaxed text-muted">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA ── */}
      <section className="relative overflow-hidden" style={{ background: 'linear-gradient(135deg, #7c2d12 0%, #9a3412 30%, #c2410c 65%, #ea580c 100%)' }}>
        <div className="pointer-events-none absolute inset-0" aria-hidden="true">
          <div style={{ position: 'absolute', top: '-30%', right: '-10%', width: '500px', height: '500px', borderRadius: '50%', background: 'radial-gradient(circle, rgba(255,255,255,0.07) 0%, transparent 65%)' }} />
          <div style={{ position: 'absolute', bottom: '-20%', left: '-5%', width: '400px', height: '400px', borderRadius: '50%', background: 'radial-gradient(circle, rgba(0,0,0,0.1) 0%, transparent 65%)' }} />
        </div>
        <div className="relative mx-auto max-w-7xl px-6 py-24 text-center">
          <h2 className="text-3xl font-bold tracking-tight text-white">Ready to deploy?</h2>
          <p className="mt-3 text-sm text-white opacity-75">
            Fork the repo, configure your agents, and run in minutes.
          </p>
          <div className="mt-8 flex justify-center gap-3">
            <Link
              href="/dashboard"
              className="rounded-xl px-6 py-3 text-sm font-semibold transition-all hover:opacity-90"
              style={{ background: 'white', color: '#c2410c' }}
            >
              Open Dashboard
            </Link>
            <a
              href="https://github.com/SNT-Lab/healthoyster-oss"
              target="_blank"
              rel="noopener noreferrer"
              className="rounded-xl border px-6 py-3 text-sm font-semibold text-white transition-colors"
              style={{ borderColor: 'rgba(255,255,255,0.35)', background: 'rgba(255,255,255,0.08)' }}
            >
              View on GitHub
            </a>
          </div>
        </div>
      </section>
    </div>
  );
}
