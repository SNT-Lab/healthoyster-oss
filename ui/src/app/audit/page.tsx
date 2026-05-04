'use client';

import { Suspense, useEffect, useState, useCallback } from 'react';
import { useSearchParams } from 'next/navigation';
import { clientApi, ApiRequestError } from '@/lib/api';
import type { AuditLogEntry, AuditVerifyResult } from '@/lib/types';
import Badge from '@/components/ui/Badge';

const PAGE_SIZE = 25;

export default function AuditPage() {
  return (
    <Suspense fallback={<AuditPageSkeleton />}>
      <AuditPageContent />
    </Suspense>
  );
}

function AuditPageSkeleton() {
  return (
    <div>
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-primary">Compliance</p>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">Audit Logs</h1>
          <p className="mt-2 max-w-lg text-sm text-muted">Loading...</p>
        </div>
      </section>
    </div>
  );
}

function AuditPageContent() {
  const searchParams = useSearchParams();
  const initialTaskId = searchParams.get('task_id') || '';

  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);

  const [filterAgent, setFilterAgent] = useState('');
  const [filterVerdict, setFilterVerdict] = useState('');
  const [filterTaskId, setFilterTaskId] = useState(initialTaskId);

  const [verifying, setVerifying] = useState<string | null>(null);
  const [verifyResults, setVerifyResults] = useState<Record<string, AuditVerifyResult>>({});

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await clientApi.listAuditLogs({
        agent: filterAgent || undefined,
        verdict: filterVerdict || undefined,
        task_id: filterTaskId || undefined,
        limit: PAGE_SIZE,
        offset,
      });
      setLogs(data);
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setError(err.detail);
      } else {
        setError('Failed to load audit logs. Is the backend running?');
      }
    } finally {
      setLoading(false);
    }
  }, [filterAgent, filterVerdict, filterTaskId, offset]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  async function handleVerify(logId: string) {
    setVerifying(logId);
    try {
      const result = await clientApi.verifyAuditLog(logId);
      setVerifyResults((prev) => ({ ...prev, [logId]: result }));
    } catch {
      setVerifyResults((prev) => ({
        ...prev,
        [logId]: { valid: false, reason: 'Verification request failed' },
      }));
    } finally {
      setVerifying(null);
    }
  }

  function handleFilter(e: React.FormEvent) {
    e.preventDefault();
    setOffset(0);
    fetchLogs();
  }

  return (
    <div>
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-primary">Compliance</p>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">Audit Logs</h1>
          <p className="mt-2 max-w-lg text-sm text-muted">
            Tamper-evident audit trail. Every action is SHA-256 hashed and Ed25519 signed.
          </p>
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-6 py-12 space-y-6">
        {/* Filters */}
        <form onSubmit={handleFilter} className="rounded-xl border border-border/60 bg-card p-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <div>
              <label htmlFor="filterAgent" className="block text-[11px] font-medium text-muted">Agent</label>
              <input
                id="filterAgent"
                type="text"
                value={filterAgent}
                onChange={(e) => setFilterAgent(e.target.value)}
                placeholder="e.g. triage"
                className="mt-1 w-full rounded-lg border border-border/60 bg-background px-3 py-2 text-xs focus:border-primary focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="filterVerdict" className="block text-[11px] font-medium text-muted">Verdict</label>
              <select
                id="filterVerdict"
                value={filterVerdict}
                onChange={(e) => setFilterVerdict(e.target.value)}
                className="mt-1 w-full rounded-lg border border-border/60 bg-background px-3 py-2 text-xs focus:border-primary focus:outline-none"
              >
                <option value="">All</option>
                <option value="approved">Approved</option>
                <option value="blocked">Blocked</option>
                <option value="escalated">Escalated</option>
              </select>
            </div>
            <div>
              <label htmlFor="filterTaskId" className="block text-[11px] font-medium text-muted">Task ID</label>
              <input
                id="filterTaskId"
                type="text"
                value={filterTaskId}
                onChange={(e) => setFilterTaskId(e.target.value)}
                placeholder="UUID"
                className="mt-1 w-full rounded-lg border border-border/60 bg-background px-3 py-2 text-xs font-mono focus:border-primary focus:outline-none"
              />
            </div>
            <div className="flex items-end">
              <button
                type="submit"
                className="w-full rounded-lg bg-primary px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-primary-dark"
              >
                Filter
              </button>
            </div>
          </div>
        </form>

        {error && (
          <div className="rounded-lg bg-red-50 px-4 py-3 text-xs text-red-700 dark:bg-red-950/40 dark:text-red-400">
            {error}
          </div>
        )}

        {/* Table */}
        <div className="overflow-hidden rounded-2xl border border-border/60 bg-card">
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border/60 bg-background-alt text-left">
                  <th className="px-6 py-3 font-medium text-muted">Timestamp</th>
                  <th className="px-6 py-3 font-medium text-muted">Agent</th>
                  <th className="px-6 py-3 font-medium text-muted">Action</th>
                  <th className="px-6 py-3 font-medium text-muted">Verdict</th>
                  <th className="px-6 py-3 font-medium text-muted">Hash</th>
                  <th className="px-6 py-3 font-medium text-muted">Verify</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="px-6 py-10 text-center text-muted">
                      Loading...
                    </td>
                  </tr>
                ) : logs.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-6 py-10 text-center text-muted">
                      No audit logs found.
                    </td>
                  </tr>
                ) : (
                  logs.map((log) => {
                    const vr = verifyResults[log.id];
                    return (
                      <tr key={log.id} className="transition-colors hover:bg-card-hover">
                        <td className="px-6 py-2.5 font-mono text-[11px]">
                          {new Date(log.timestamp).toLocaleString()}
                        </td>
                        <td className="px-6 py-2.5">{log.source_agent}</td>
                        <td className="px-6 py-2.5 text-muted">{log.action}</td>
                        <td className="px-6 py-2.5">
                          <Badge variant={['approved', 'allowed'].includes(log.verdict) ? 'compliant' : 'violation'}>
                            {log.verdict}
                          </Badge>
                        </td>
                        <td className="px-6 py-2.5 font-mono text-[10px] text-muted-light">
                          {log.content_hash.slice(0, 16)}...
                        </td>
                        <td className="px-6 py-2.5">
                          {vr ? (
                            <Badge variant={vr.valid ? 'compliant' : 'violation'}>
                              {vr.valid ? 'valid' : 'invalid'}
                            </Badge>
                          ) : (
                            <button
                              onClick={() => handleVerify(log.id)}
                              disabled={verifying === log.id}
                              className="text-[11px] text-primary hover:text-primary-dark disabled:opacity-50"
                            >
                              {verifying === log.id ? '...' : 'Verify'}
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between">
          <button
            onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
            disabled={offset === 0}
            className="rounded-lg border border-border px-4 py-2 text-xs font-medium transition-colors hover:bg-card disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Previous
          </button>
          <span className="text-[11px] text-muted">
            Showing {offset + 1}&ndash;{offset + logs.length}
          </span>
          <button
            onClick={() => setOffset(offset + PAGE_SIZE)}
            disabled={logs.length < PAGE_SIZE}
            className="rounded-lg border border-border px-4 py-2 text-xs font-medium transition-colors hover:bg-card disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
