'use client';

import { useState } from 'react';
import { clientApi, ApiRequestError } from '@/lib/api';

interface EmailEntry {
  id: string;
  email: string;
  added_by: string | null;
  created_at: string;
}

interface Props {
  initialEmails: EmailEntry[];
  allowlistActive: boolean;
}

export default function AllowedEmailsManager({ initialEmails, allowlistActive }: Props) {
  const [emails, setEmails] = useState<EmailEntry[]>(initialEmails);
  const [newEmail, setNewEmail] = useState('');
  const [adding, setAdding] = useState(false);
  const [removing, setRemoving] = useState<string | null>(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const isActive = emails.length > 0 || allowlistActive;

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!newEmail.trim()) return;
    setAdding(true);
    setError('');
    setSuccess('');
    try {
      await clientApi.addAllowedEmail(newEmail.trim());
      const refreshed = await clientApi.listAllowedEmails();
      setEmails(refreshed.emails);
      setNewEmail('');
      setSuccess(`${newEmail.trim()} added to allowlist`);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.detail : 'Failed to add email');
    } finally {
      setAdding(false);
    }
  }

  async function handleRemove(email: string) {
    setRemoving(email);
    setError('');
    setSuccess('');
    try {
      await clientApi.removeAllowedEmail(email);
      setEmails((prev) => prev.filter((e) => e.email !== email));
      setSuccess(`${email} removed from allowlist`);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.detail : 'Failed to remove email');
    } finally {
      setRemoving(null);
    }
  }

  return (
    <div className="rounded-xl border border-border/60 bg-card p-8">
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-xs font-medium uppercase tracking-[0.2em] text-muted">
            Allowed Google Accounts
          </h2>
          <p className="mt-2 text-xs text-muted">
            {isActive
              ? 'Allowlist is active — only listed Google accounts may sign in.'
              : 'Allowlist is empty — any Google account can sign in. Add an email to restrict access.'}
          </p>
          <p className="mt-1 text-[11px] text-muted-light">
            Applies to Google OAuth only. The admin (credentials) login is unaffected.
          </p>
        </div>
        <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-[10px] font-medium ${
          isActive
            ? 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-400'
            : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400'
        }`}>
          {isActive ? 'restricted' : 'open'}
        </span>
      </div>

      <form onSubmit={handleAdd} className="mt-6 flex gap-2">
        <input
          type="email"
          value={newEmail}
          onChange={(e) => setNewEmail(e.target.value)}
          placeholder="user@example.com"
          className="flex-1 rounded-lg border border-border/60 bg-background px-3 py-2 text-sm outline-none focus:border-primary"
        />
        <button
          type="submit"
          disabled={adding || !newEmail.trim()}
          className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-primary-dark disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {adding ? 'Adding…' : 'Add'}
        </button>
      </form>

      {error && (
        <p className="mt-3 text-xs text-red-600 dark:text-red-400">{error}</p>
      )}
      {success && (
        <p className="mt-3 text-xs text-emerald-600 dark:text-emerald-400">{success}</p>
      )}

      {emails.length > 0 ? (
        <ul className="mt-4 divide-y divide-border/60">
          {emails.map((entry) => (
            <li key={entry.id} className="flex items-center justify-between py-3">
              <div>
                <p className="text-xs font-medium">{entry.email}</p>
                <p className="text-[11px] text-muted-light">
                  Added {new Date(entry.created_at).toLocaleDateString()}
                  {entry.added_by ? ` by ${entry.added_by}` : ''}
                </p>
              </div>
              <button
                onClick={() => handleRemove(entry.email)}
                disabled={removing === entry.email}
                className="text-[11px] text-red-500 hover:text-red-700 disabled:opacity-50"
              >
                {removing === entry.email ? 'Removing…' : 'Remove'}
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-4 text-xs text-muted-light">No emails in the allowlist yet.</p>
      )}
    </div>
  );
}
