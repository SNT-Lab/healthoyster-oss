'use client';

import { useState, useEffect, useCallback } from 'react';
import { clientApi, ApiRequestError } from '@/lib/api';
import type { TaskRecord, TaskResult } from '@/lib/types';
import Badge from '@/components/ui/Badge';
import Link from 'next/link';

type BadgeVariant = 'completed' | 'failed' | 'running' | 'pending' | 'degraded';

function statusVariant(status: string): BadgeVariant {
  if (status === 'completed' || status === 'done') return 'completed';
  if (status === 'completed_no_audit') return 'degraded';
  if (status === 'failed' || status === 'error') return 'failed';
  if (status === 'running') return 'running';
  return 'pending';
}

function relativeTime(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime();
  const sec = Math.floor(diff / 1000);
  if (sec < 60) return `${sec}s ago`;
  const min = Math.floor(sec / 60);
  if (min < 60) return `${min}m ago`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr}h ago`;
  return new Date(iso).toLocaleDateString();
}

const AGENT_OPTIONS = [
  'triage',
  'note_prep',
  'ehr_checker',
  'scheduling',
  'insurance_auth',
  'imaging_order',
  'patient_prep',
  'worklist_manager',
  'patient_history',
  'image_qa',
  'prior_comparison',
  'ai_detection',
  'lesion_measurement',
  'differential_dx',
  'report_dictation',
  'report_signoff',
  'report_distribution',
  'radiology_report',
  'critical_results',
  'billing_coding',
  'claims_processor',
  'quality_review',
  'patient_followup',
];

export default function TasksPage() {
  const [taskType, setTaskType] = useState('triage');
  const [context, setContext] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [sessionResults, setSessionResults] = useState<TaskResult[]>([]);
  const [history, setHistory] = useState<TaskRecord[]>([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    try {
      const rows = await clientApi.listTasks({ limit: 50 });
      setHistory(rows);
    } catch {
      // silently ignore — history is best-effort
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      const result = await clientApi.submitTask({
        task: taskType,
        input: { context },
      });
      setSessionResults((prev) => [result, ...prev]);
      setContext('');
      // Refresh history after a short delay to pick up the new record
      setTimeout(loadHistory, 800);
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setError(err.detail);
      } else {
        setError('Failed to submit task. Is the backend running?');
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-primary">Orchestration</p>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">Tasks</h1>
          <p className="mt-2 max-w-lg text-sm text-muted">
            Submit tasks to the orchestrator. Each task is routed to the appropriate agent,
            policy-checked, and audit-logged.
          </p>
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-6 py-12 space-y-10">
        {/* Submit form */}
        <div className="rounded-xl border border-border/60 bg-card p-8">
          <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">Submit Task</h2>
          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="taskType" className="block text-xs font-medium">
                Agent / Task Type
              </label>
              <select
                id="taskType"
                value={taskType}
                onChange={(e) => setTaskType(e.target.value)}
                className="mt-1 w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm focus:border-primary focus:outline-none"
              >
                {AGENT_OPTIONS.map((a) => (
                  <option key={a} value={a}>{a}</option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="context" className="block text-xs font-medium">
                Patient / Clinical Context
              </label>
              <textarea
                id="context"
                value={context}
                onChange={(e) => setContext(e.target.value)}
                rows={4}
                placeholder="Describe the patient case or clinical context..."
                className="mt-1 w-full rounded-lg border border-border/60 bg-background px-4 py-2.5 text-sm placeholder:text-muted-light focus:border-primary focus:outline-none"
              />
            </div>

            {error && (
              <div className="rounded-lg bg-red-50 px-4 py-3 text-xs text-red-700 dark:bg-red-950/40 dark:text-red-400">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting || !context.trim()}
              className="rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-dark disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {submitting ? 'Submitting...' : 'Submit Task'}
            </button>
          </form>
        </div>

        {/* Session results (immediate feedback) */}
        {sessionResults.length > 0 && (
          <div>
            <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">
              This Session ({sessionResults.length})
            </h2>
            <div className="mt-4 space-y-3">
              {sessionResults.map((result) => (
                <div key={result.task_id} className="rounded-xl border border-border/60 bg-card p-6">
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="text-sm font-semibold">Task {result.task_id.slice(0, 8)}</h3>
                        <Badge variant={statusVariant(result.status)}>{result.status}</Badge>
                      </div>
                      {result.agent && (
                        <p className="mt-0.5 text-[11px] text-muted-light">Routed to: {result.agent}</p>
                      )}
                    </div>
                    {result.audit_log_ids.length > 0 && (
                      <Link
                        href={`/audit?task_id=${result.task_id}`}
                        className="text-[11px] text-primary hover:text-primary-dark"
                      >
                        {result.audit_log_ids.length} audit entries
                      </Link>
                    )}
                  </div>
                  {result.output && (
                    <div className="mt-4">
                      <p className="text-[11px] font-medium uppercase tracking-widest text-muted-light">Output</p>
                      <pre className="mt-2 rounded-lg bg-background-alt p-4 text-xs font-mono leading-relaxed overflow-x-auto max-h-64">
                        {JSON.stringify(result.output, null, 2)}
                      </pre>
                    </div>
                  )}
                  {result.error && (
                    <p className="mt-3 text-xs text-danger">{result.error}</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Persistent task history */}
        <div>
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">
              Task History ({history.length})
            </h2>
            <button
              onClick={loadHistory}
              className="text-[11px] text-primary hover:text-primary-dark"
            >
              Refresh
            </button>
          </div>

          {historyLoading ? (
            <div className="mt-4 rounded-xl border border-border/60 bg-card py-10 text-center">
              <p className="text-xs text-muted">Loading history...</p>
            </div>
          ) : history.length === 0 ? (
            <div className="mt-4 rounded-xl border border-border/60 bg-card py-10 text-center">
              <p className="text-xs text-muted">No task records yet. Submit a task above.</p>
            </div>
          ) : (
            <div className="mt-4 overflow-hidden rounded-xl border border-border/60">
              <table className="w-full text-sm">
                <thead className="border-b border-border/60 bg-background-alt">
                  <tr>
                    <th className="px-4 py-3 text-left text-[11px] font-medium uppercase tracking-widest text-muted-light">Task ID</th>
                    <th className="px-4 py-3 text-left text-[11px] font-medium uppercase tracking-widest text-muted-light">Agent</th>
                    <th className="px-4 py-3 text-left text-[11px] font-medium uppercase tracking-widest text-muted-light">Status</th>
                    <th className="px-4 py-3 text-left text-[11px] font-medium uppercase tracking-widest text-muted-light">Summary</th>
                    <th className="px-4 py-3 text-left text-[11px] font-medium uppercase tracking-widest text-muted-light">Pipeline</th>
                    <th className="px-4 py-3 text-left text-[11px] font-medium uppercase tracking-widest text-muted-light">When</th>
                    <th className="px-4 py-3 text-left text-[11px] font-medium uppercase tracking-widest text-muted-light">Audit</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60 bg-card">
                  {history.map((rec) => (
                    <>
                      <tr
                        key={rec.id}
                        className="cursor-pointer hover:bg-background-alt/50"
                        onClick={() => setExpandedId(expandedId === rec.id ? null : rec.id)}
                      >
                        <td className="px-4 py-3 font-mono text-xs text-muted">{rec.task_id.slice(0, 8)}</td>
                        <td className="px-4 py-3 text-xs font-medium">{rec.agent_name}</td>
                        <td className="px-4 py-3">
                          <Badge variant={statusVariant(rec.status)}>{rec.status}</Badge>
                        </td>
                        <td className="px-4 py-3 text-xs text-muted max-w-[200px] truncate">{rec.input_summary ?? '—'}</td>
                        <td className="px-4 py-3 text-xs text-muted">{rec.pipeline_name ?? '—'}</td>
                        <td className="px-4 py-3 text-[11px] text-muted-light whitespace-nowrap">{relativeTime(rec.created_at)}</td>
                        <td className="px-4 py-3">
                          {rec.audit_log_ids.length > 0 ? (
                            <Link
                              href={`/audit?task_id=${rec.task_id}`}
                              className="text-[11px] text-primary hover:text-primary-dark"
                              onClick={(e) => e.stopPropagation()}
                            >
                              {rec.audit_log_ids.length} entries
                            </Link>
                          ) : (
                            <span className="text-[11px] text-muted-light">—</span>
                          )}
                        </td>
                      </tr>
                      {expandedId === rec.id && (
                        <tr key={`${rec.id}-expanded`}>
                          <td colSpan={7} className="bg-background-alt px-6 py-4">
                            {rec.error && (
                              <p className="mb-2 text-xs text-danger">{rec.error}</p>
                            )}
                            {rec.output ? (
                              <pre className="rounded-lg bg-background p-4 text-xs font-mono leading-relaxed overflow-x-auto max-h-64">
                                {JSON.stringify(rec.output, null, 2)}
                              </pre>
                            ) : (
                              <p className="text-xs text-muted">No output stored.</p>
                            )}
                          </td>
                        </tr>
                      )}
                    </>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
