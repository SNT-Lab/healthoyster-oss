'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { clientApi, ApiRequestError } from '@/lib/api';
import type { AgentCreateResponse, SandboxConfig } from '@/lib/types';
import Link from 'next/link';

const DEFAULT_SANDBOX: SandboxConfig = {
  memory_mb: 512,
  cpu_limit: 0.5,
  read_only_fs: true,
  no_new_privileges: true,
  capabilities: [],
  network_mode: 'internal',
};

export default function CreateAgentPage() {
  const router = useRouter();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [modelProvider, setModelProvider] = useState('openai');
  const [systemPrompt, setSystemPrompt] = useState('');
  const [toolsInput, setToolsInput] = useState('');
  const [skillsInput, setSkillsInput] = useState('');
  const [sandbox, setSandbox] = useState<SandboxConfig>(DEFAULT_SANDBOX);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<AgentCreateResponse | null>(null);
  const [activeFile, setActiveFile] = useState('agent.py');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setResult(null);

    const tools = toolsInput.split(',').map((t) => t.trim()).filter(Boolean);
    const skills = skillsInput.split(',').map((s) => s.trim()).filter(Boolean);

    try {
      const response = await clientApi.createAgent({
        name,
        description,
        model_provider: modelProvider,
        system_prompt: systemPrompt,
        tools,
        skills,
        sandbox,
      });

      if (response.deploy_required) {
        setResult(response);
        setActiveFile(Object.keys(response.generated_files)[0] ?? 'agent.py');
      } else {
        router.push('/agents');
      }
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setError(err.detail);
      } else {
        setError('Failed to create agent');
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (result) {
    const files = Object.entries(result.generated_files);
    return (
      <div>
        <section className="border-b border-border/60 bg-hero-bg">
          <div className="mx-auto max-w-7xl px-6 py-16">
            <Link href="/agents" className="text-xs text-primary hover:text-primary-dark">
              &larr; Back to Agents
            </Link>
            <h1 className="mt-3 text-3xl font-bold tracking-tight">Agent Saved</h1>
          </div>
        </section>

        <div className="mx-auto max-w-4xl px-6 py-12 space-y-6">
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-6">
            <p className="text-sm font-semibold text-amber-600 dark:text-amber-400">
              Deploy required to activate
            </p>
            <p className="mt-1 text-xs text-muted">
              Agent <span className="font-mono font-semibold">{result.agent}</span> is saved to the
              database. To activate it, commit the generated files to the repo and redeploy:
            </p>
            <ol className="mt-3 space-y-1 text-xs text-muted list-decimal list-inside">
              <li>Copy each file below into <span className="font-mono">agents/{result.agent}/</span> in the repo</li>
              <li>Run <span className="font-mono">git add agents/{result.agent}/ && git commit -m &quot;feat: add {result.agent} agent&quot;</span></li>
              <li>Push and let CI rebuild the images — the agent will appear as active after redeploy</li>
            </ol>
          </div>

          <div className="rounded-xl border border-border/60 bg-card overflow-hidden">
            <div className="flex border-b border-border/60 overflow-x-auto">
              {files.map(([filename]) => (
                <button
                  key={filename}
                  onClick={() => setActiveFile(filename)}
                  className={`px-4 py-2.5 text-xs font-mono whitespace-nowrap transition-colors ${
                    activeFile === filename
                      ? 'border-b-2 border-primary text-primary bg-primary/5'
                      : 'text-muted hover:text-foreground'
                  }`}
                >
                  {filename}
                </button>
              ))}
            </div>
            <pre className="p-6 text-[11px] font-mono leading-relaxed overflow-x-auto max-h-[32rem] text-foreground/80 bg-background/60">
              {result.generated_files[activeFile] ?? ''}
            </pre>
          </div>

          <div className="flex gap-3">
            <Link
              href="/agents"
              className="rounded-lg bg-primary px-6 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-dark"
            >
              Back to Agents
            </Link>
            <button
              onClick={() => {
                const text = result.generated_files[activeFile] ?? '';
                navigator.clipboard.writeText(text);
              }}
              className="rounded-lg border border-border/60 px-6 py-2.5 text-sm font-medium transition-colors hover:bg-card"
            >
              Copy {activeFile}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <Link href="/agents" className="text-xs text-primary hover:text-primary-dark">
            &larr; Back to Agents
          </Link>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">Create Agent</h1>
          <p className="mt-2 max-w-lg text-sm text-muted">
            Build a new agent from template. The agent will be created on disk and registered in
            the system. Trigger a hot-reload to activate it.
          </p>
        </div>
      </section>

      <div className="mx-auto max-w-3xl px-6 py-12">
        <form onSubmit={handleSubmit} className="space-y-8">
          <div className="rounded-xl border border-border/60 bg-card p-8">
            <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">
              Agent Details
            </h2>
            <div className="mt-6 space-y-4">
              <div>
                <label className="mb-1 block text-xs font-medium">Name</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  placeholder="e.g. prescription_checker"
                  className="w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">Description</label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  rows={2}
                  placeholder="What does this agent do?"
                  className="w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary"
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="mb-1 block text-xs font-medium">Model Provider</label>
                  <select
                    value={modelProvider}
                    onChange={(e) => setModelProvider(e.target.value)}
                    className="w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary"
                  >
                    <option value="openai">OpenAI</option>
                    <option value="google">Google (Gemini)</option>
                    <option value="anthropic">Anthropic</option>
                    <option value="local">Local / Custom</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium">
                    Skills <span className="text-muted-light">(comma-separated)</span>
                  </label>
                  <input
                    type="text"
                    value={skillsInput}
                    onChange={(e) => setSkillsInput(e.target.value)}
                    placeholder="e.g. triage, diagnosis"
                    className="w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">System Prompt</label>
                <textarea
                  value={systemPrompt}
                  onChange={(e) => setSystemPrompt(e.target.value)}
                  rows={4}
                  placeholder="Instructions for the agent's behavior..."
                  className="w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm font-mono outline-none transition-colors focus:border-primary"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">
                  Tools <span className="text-muted-light">(comma-separated function names)</span>
                </label>
                <input
                  type="text"
                  value={toolsInput}
                  onChange={(e) => setToolsInput(e.target.value)}
                  placeholder="e.g. check_interactions, verify_dosage"
                  className="w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary"
                />
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-border/60 bg-card p-8">
            <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">
              Sandbox Configuration
            </h2>
            <div className="mt-6 grid grid-cols-2 gap-4">
              <div>
                <label className="mb-1 block text-xs font-medium">Memory (MB)</label>
                <input
                  type="number"
                  value={sandbox.memory_mb}
                  onChange={(e) =>
                    setSandbox({ ...sandbox, memory_mb: parseInt(e.target.value) || 512 })
                  }
                  min={64}
                  max={4096}
                  className="w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium">CPU Limit (cores)</label>
                <input
                  type="number"
                  value={sandbox.cpu_limit}
                  onChange={(e) =>
                    setSandbox({ ...sandbox, cpu_limit: parseFloat(e.target.value) || 0.5 })
                  }
                  step={0.1}
                  min={0.1}
                  max={4.0}
                  className="w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm outline-none transition-colors focus:border-primary"
                />
              </div>
              <div className="flex items-center gap-3">
                <input
                  type="checkbox"
                  id="read_only_fs"
                  checked={sandbox.read_only_fs}
                  onChange={(e) =>
                    setSandbox({ ...sandbox, read_only_fs: e.target.checked })
                  }
                  className="rounded border-border/60"
                />
                <label htmlFor="read_only_fs" className="text-xs font-medium">
                  Read-only filesystem
                </label>
              </div>
              <div className="flex items-center gap-3">
                <input
                  type="checkbox"
                  id="no_new_privileges"
                  checked={sandbox.no_new_privileges}
                  onChange={(e) =>
                    setSandbox({ ...sandbox, no_new_privileges: e.target.checked })
                  }
                  className="rounded border-border/60"
                />
                <label htmlFor="no_new_privileges" className="text-xs font-medium">
                  No new privileges
                </label>
              </div>
            </div>
          </div>

          {error && (
            <div className="rounded-lg bg-red-50 px-4 py-3 text-xs text-red-700 dark:bg-red-950/40 dark:text-red-400">
              {error}
            </div>
          )}

          <div className="flex gap-3">
            <button
              type="submit"
              disabled={submitting || !name.trim()}
              className="rounded-lg bg-primary px-6 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-dark disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {submitting ? 'Creating...' : 'Create Agent'}
            </button>
            <Link
              href="/agents"
              className="rounded-lg border border-border px-6 py-2.5 text-sm font-medium text-foreground transition-colors hover:bg-card"
            >
              Cancel
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
}
