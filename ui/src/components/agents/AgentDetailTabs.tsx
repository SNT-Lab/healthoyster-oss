'use client';

import { useState } from 'react';
import Link from 'next/link';

import Badge from '@/components/ui/Badge';
import { clientApi } from '@/lib/api';
import type { AgentDetail, AuditLogEntry, SkillItem } from '@/lib/types';

interface AgentDetailTabsProps {
  agent: AgentDetail;
  initialSkillMd: string;
  auditLogs: AuditLogEntry[];
}

type Tab = 'overview' | 'skills' | 'instructions' | 'api-keys';

function normaliseSkills(raw: unknown): SkillItem[] {
  if (!Array.isArray(raw)) return [];
  return raw.map((s) => {
    if (typeof s === 'object' && s !== null) {
      const obj = s as Record<string, unknown>;
      return {
        name: (obj.name as string) ?? '',
        description: (obj.description as string) ?? '',
        tags: Array.isArray(obj.tags) ? (obj.tags as string[]) : [],
      };
    }
    return { name: String(s), description: '', tags: [] };
  });
}

export default function AgentDetailTabs({ agent, initialSkillMd, auditLogs }: AgentDetailTabsProps) {
  const [activeTab, setActiveTab] = useState<Tab>('overview');

  // Skills tab state
  const [skills, setSkills] = useState<SkillItem[]>(
    () => normaliseSkills(agent.agent_card?.skills)
  );
  const [skillsSaving, setSkillsSaving] = useState(false);
  const [skillsMsg, setSkillsMsg] = useState<{ ok: boolean; text: string } | null>(null);

  // Instructions tab state
  const [content, setContent] = useState(initialSkillMd);
  const [instrSaving, setInstrSaving] = useState(false);
  const [instrMsg, setInstrMsg] = useState<{ ok: boolean; text: string } | null>(null);

  // API Keys tab state
  const [apiKeyPairs, setApiKeyPairs] = useState<{ name: string; value: string }[]>([
    { name: '', value: '' },
  ]);
  const [apiKeySaving, setApiKeySaving] = useState(false);
  const [apiKeyMsg, setApiKeyMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [existingKeys, setExistingKeys] = useState<Record<string, string> | null>(null);
  const [keysLoaded, setKeysLoaded] = useState(false);

  const tabs: { id: Tab; label: string }[] = [
    { id: 'overview', label: 'Overview' },
    { id: 'skills', label: 'Skills' },
    { id: 'instructions', label: 'Instructions' },
    { id: 'api-keys', label: 'API Keys' },
  ];

  const handleSaveSkills = async () => {
    setSkillsSaving(true);
    setSkillsMsg(null);
    try {
      await clientApi.updateSkills(agent.name, skills);
      setSkillsMsg({ ok: true, text: 'Skills saved.' });
    } catch (err) {
      setSkillsMsg({ ok: false, text: err instanceof Error ? err.message : 'Save failed' });
    } finally {
      setSkillsSaving(false);
    }
  };

  const handleSaveInstructions = async () => {
    setInstrSaving(true);
    setInstrMsg(null);
    try {
      await clientApi.updateSkillMd(agent.name, content);
      setInstrMsg({ ok: true, text: 'Instructions saved.' });
    } catch (err) {
      setInstrMsg({ ok: false, text: err instanceof Error ? err.message : 'Save failed' });
    } finally {
      setInstrSaving(false);
    }
  };

  const handleTabClick = async (tab: Tab) => {
    setActiveTab(tab);
    if (tab === 'api-keys' && !keysLoaded) {
      try {
        const data = await clientApi.getAgentApiKeys(agent.name);
        setExistingKeys(data.keys);
        setKeysLoaded(true);
      } catch {
        setExistingKeys({});
        setKeysLoaded(true);
      }
    }
  };

  const handleSaveApiKeys = async () => {
    setApiKeySaving(true);
    setApiKeyMsg(null);
    const pairs = apiKeyPairs.filter((p) => p.name.trim() && p.value.trim());
    if (pairs.length === 0) {
      setApiKeyMsg({ ok: false, text: 'Enter at least one key name and value.' });
      setApiKeySaving(false);
      return;
    }
    try {
      const keysMap = Object.fromEntries(pairs.map((p) => [p.name.trim(), p.value.trim()]));
      const result = await clientApi.updateAgentApiKeys(agent.name, keysMap);
      setExistingKeys(result.keys);
      setApiKeyPairs([{ name: '', value: '' }]);
      setApiKeyMsg({ ok: true, text: `${pairs.length} key(s) saved.` });
    } catch (err) {
      setApiKeyMsg({ ok: false, text: err instanceof Error ? err.message : 'Save failed' });
    } finally {
      setApiKeySaving(false);
    }
  };

  return (
    <div>
      {/* Hero */}
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <div className="flex items-center gap-2">
            <Badge variant={agent.is_active ? 'healthy' : 'error'}>
              {agent.is_active ? 'active' : 'inactive'}
            </Badge>
            {agent.agent_card?.mode === 'demo' && (
              <span className="inline-flex items-center rounded-full bg-amber-50 px-2.5 py-1 text-[10px] font-medium text-amber-700 dark:bg-amber-950/40 dark:text-amber-400">
                demo mode
              </span>
            )}
            <span className="text-[10px] font-mono text-muted-light">v{agent.version}</span>
          </div>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">{agent.name}</h1>
          <p className="mt-2 text-sm text-muted">{agent.description || 'No description.'}</p>
          {agent.agent_card?.mode === 'demo' && (
            <p className="mt-3 text-xs text-amber-700 dark:text-amber-400">
              This agent uses templated responses for demonstration purposes — it does not make live AI inference calls.
            </p>
          )}
        </div>
      </section>

      {/* Tab bar */}
      <div className="border-b border-border/60 bg-card">
        <div className="mx-auto max-w-7xl px-6">
          <div className="flex gap-0">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => handleTabClick(tab.id)}
                className={`px-5 py-3.5 text-xs transition-colors ${
                  activeTab === tab.id
                    ? 'border-b-2 border-primary text-primary font-medium'
                    : 'text-muted hover:text-foreground'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Tab content */}
      <div className="mx-auto max-w-7xl px-6 py-12 space-y-12">
        {/* ── Overview ── */}
        {activeTab === 'overview' && (
          <>
            {agent.agent_card && (
              <section className="rounded-xl border border-border/60 bg-card p-8">
                <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Agent Card</h2>
                <div className="mt-4">
                  {Array.isArray(agent.agent_card.skills) && agent.agent_card.skills.length > 0 && (
                    <div className="mb-4">
                      <p className="text-[11px] font-medium uppercase tracking-widest text-muted-light">Skills</p>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {(agent.agent_card.skills as unknown[]).map((skill) => {
                          const label = typeof skill === 'object' && skill !== null
                            ? (skill as Record<string, unknown>).name as string
                            : String(skill);
                          return <Badge key={label}>{label}</Badge>;
                        })}
                      </div>
                    </div>
                  )}
                  <pre className="rounded-lg bg-background-alt p-4 text-xs font-mono leading-relaxed overflow-x-auto">
                    {JSON.stringify(agent.agent_card, null, 2)}
                  </pre>
                </div>
              </section>
            )}

            <section className="rounded-xl border border-border/60 bg-card p-8">
              <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Policy Configuration</h2>
              {agent.policy ? (
                <pre className="mt-4 rounded-lg bg-background-alt p-4 text-xs font-mono leading-relaxed overflow-x-auto">
                  {JSON.stringify(agent.policy, null, 2)}
                </pre>
              ) : (
                <p className="mt-4 text-xs text-muted">
                  No per-agent policy configured. Using global{' '}
                  <code className="font-mono text-primary">hipaa_default.yaml</code>.
                </p>
              )}
            </section>

            {agent.last_heartbeat && (
              <section className="rounded-xl border border-border/60 bg-card p-8">
                <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Health</h2>
                <div className="mt-4 flex items-center gap-4">
                  <div className="rounded-lg bg-background-alt px-4 py-3">
                    <p className="text-[11px] text-muted">Last Heartbeat</p>
                    <p className="mt-1 text-xs font-mono font-medium">
                      {new Date(agent.last_heartbeat).toLocaleString()}
                    </p>
                  </div>
                </div>
              </section>
            )}

            <section>
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">
                  Recent Audit Activity ({auditLogs.length})
                </h2>
                <Link href={`/audit?agent=${agent.name}`} className="text-xs text-primary hover:text-primary-dark">
                  View all
                </Link>
              </div>
              {auditLogs.length === 0 ? (
                <div className="mt-4 rounded-xl border border-border/60 bg-card py-10 text-center">
                  <p className="text-xs text-muted">No audit entries for this agent yet.</p>
                </div>
              ) : (
                <div className="mt-4 space-y-2">
                  {auditLogs.map((log) => (
                    <div key={log.id} className="flex items-center justify-between rounded-xl border border-border/60 bg-card px-6 py-3">
                      <div className="flex items-center gap-3">
                        <Badge variant={['approved', 'allowed'].includes(log.verdict) ? 'compliant' : 'violation'}>
                          {log.verdict}
                        </Badge>
                        <span className="text-xs font-medium">{log.action}</span>
                      </div>
                      <span className="text-[11px] font-mono text-muted-light">
                        {new Date(log.timestamp).toLocaleString()}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </>
        )}

        {/* ── Skills ── */}
        {activeTab === 'skills' && (
          <section className="rounded-xl border border-border/60 bg-card p-8">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Structured Skills</h2>
              <button
                onClick={() => setSkills((s) => [...s, { name: '', description: '', tags: [] }])}
                className="rounded-lg border border-border/60 px-3 py-1.5 text-xs transition-colors hover:bg-primary/8"
              >
                Add Skill
              </button>
            </div>

            <div className="mt-6 space-y-4">
              {skills.length === 0 && (
                <p className="text-xs text-muted">No skills yet. Click Add Skill to create one.</p>
              )}
              {skills.map((skill, i) => (
                <div key={i} className="flex gap-3 items-start">
                  <div className="flex-1 grid grid-cols-3 gap-3">
                    <input
                      value={skill.name}
                      onChange={(e) => setSkills((s) => s.map((sk, j) => j === i ? { ...sk, name: e.target.value } : sk))}
                      placeholder="Name"
                      className="rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none focus:border-primary"
                    />
                    <input
                      value={skill.description}
                      onChange={(e) => setSkills((s) => s.map((sk, j) => j === i ? { ...sk, description: e.target.value } : sk))}
                      placeholder="Description"
                      className="rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none focus:border-primary"
                    />
                    <input
                      value={skill.tags.join(', ')}
                      onChange={(e) => setSkills((s) => s.map((sk, j) => j === i ? { ...sk, tags: e.target.value.split(',').map((t) => t.trim()).filter(Boolean) } : sk))}
                      placeholder="Tags (comma-separated)"
                      className="rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none focus:border-primary"
                    />
                  </div>
                  <button
                    onClick={() => setSkills((s) => s.filter((_, j) => j !== i))}
                    className="rounded-lg border border-red-500/30 px-3 py-2.5 text-xs text-red-500 transition-colors hover:bg-red-500/8"
                  >
                    Remove
                  </button>
                </div>
              ))}
            </div>

            <div className="mt-6 flex items-center gap-3">
              <button
                onClick={handleSaveSkills}
                disabled={skillsSaving}
                className="rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-dark disabled:opacity-50"
              >
                {skillsSaving ? 'Saving…' : 'Save Skills'}
              </button>
              {skillsMsg && (
                <span className={`text-xs ${skillsMsg.ok ? 'text-green-600' : 'text-red-500'}`}>
                  {skillsMsg.text}
                </span>
              )}
            </div>
          </section>
        )}

        {/* ── Instructions ── */}
        {activeTab === 'instructions' && (
          <section className="rounded-xl border border-border/60 bg-card p-8">
            <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">skill.md</h2>
            <p className="mt-1 text-xs text-muted">
              Free-form markdown instructions for this agent. Saved directly to{' '}
              <code className="font-mono text-primary">/agents/{agent.name}/skill.md</code>.
            </p>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              rows={20}
              className="mt-4 font-mono w-full rounded-lg border border-border/60 bg-background p-4 text-sm outline-none focus:border-primary resize-y"
              placeholder={`# ${agent.name}\n\n## Role\nDescribe what this agent does.\n\n## Skills\nList capabilities here.`}
            />
            <div className="mt-4 flex items-center gap-3">
              <button
                onClick={handleSaveInstructions}
                disabled={instrSaving}
                className="rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-dark disabled:opacity-50"
              >
                {instrSaving ? 'Saving…' : 'Save Instructions'}
              </button>
              {instrMsg && (
                <span className={`text-xs ${instrMsg.ok ? 'text-green-600' : 'text-red-500'}`}>
                  {instrMsg.text}
                </span>
              )}
            </div>
          </section>
        )}

        {/* ── API Keys ── */}
        {activeTab === 'api-keys' && (
          <section className="space-y-6">
            <div className="rounded-xl border border-border/60 bg-card p-8">
              <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Configured Keys</h2>
              <p className="mt-1 text-xs text-muted">
                Key values are stored securely and never shown again after saving.
              </p>
              {!keysLoaded ? (
                <p className="mt-4 text-xs text-muted-light">Loading…</p>
              ) : existingKeys && Object.keys(existingKeys).length > 0 ? (
                <ul className="mt-4 divide-y divide-border/60">
                  {Object.keys(existingKeys).map((keyName) => (
                    <li key={keyName} className="flex items-center justify-between py-3">
                      <span className="text-xs font-mono font-medium">{keyName}</span>
                      <span className="text-xs font-mono text-muted-light">***</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-4 text-xs text-muted-light">No API keys configured yet.</p>
              )}
            </div>

            <div className="rounded-xl border border-border/60 bg-card p-8">
              <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Add / Update Keys</h2>
              <p className="mt-1 text-xs text-muted">
                Keys are injected into the agent at invocation time. Use any name (e.g.{' '}
                <code className="font-mono text-primary">anthropic_api_key</code>,{' '}
                <code className="font-mono text-primary">openai_api_key</code>).
              </p>

              <div className="mt-6 space-y-3">
                {apiKeyPairs.map((pair, i) => (
                  <div key={i} className="flex gap-3">
                    <input
                      value={pair.name}
                      onChange={(e) =>
                        setApiKeyPairs((prev) =>
                          prev.map((p, j) => (j === i ? { ...p, name: e.target.value } : p))
                        )
                      }
                      placeholder="Key name (e.g. anthropic_api_key)"
                      className="flex-1 rounded-lg border border-border/60 bg-background px-3 py-2 text-sm font-mono outline-none focus:border-primary"
                    />
                    <input
                      value={pair.value}
                      type="password"
                      onChange={(e) =>
                        setApiKeyPairs((prev) =>
                          prev.map((p, j) => (j === i ? { ...p, value: e.target.value } : p))
                        )
                      }
                      placeholder="Value"
                      className="flex-1 rounded-lg border border-border/60 bg-background px-3 py-2 text-sm font-mono outline-none focus:border-primary"
                    />
                    {apiKeyPairs.length > 1 && (
                      <button
                        onClick={() => setApiKeyPairs((prev) => prev.filter((_, j) => j !== i))}
                        className="text-xs text-red-500 hover:text-red-700 px-2"
                      >
                        Remove
                      </button>
                    )}
                  </div>
                ))}
                <button
                  onClick={() => setApiKeyPairs((prev) => [...prev, { name: '', value: '' }])}
                  className="text-xs text-primary hover:text-primary-dark"
                >
                  + Add another key
                </button>
              </div>

              <div className="mt-6 flex items-center gap-3">
                <button
                  onClick={handleSaveApiKeys}
                  disabled={apiKeySaving}
                  className="rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-dark disabled:opacity-50"
                >
                  {apiKeySaving ? 'Saving…' : 'Save Keys'}
                </button>
                {apiKeyMsg && (
                  <span className={`text-xs ${apiKeyMsg.ok ? 'text-green-600' : 'text-red-500'}`}>
                    {apiKeyMsg.text}
                  </span>
                )}
              </div>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
