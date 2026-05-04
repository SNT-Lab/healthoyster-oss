'use client';

import { useState } from 'react';
import { useWorkspace } from '@/lib/workspace-context';

export default function WorkspaceSwitcher() {
  const { workspaces, activeWorkspace, setActiveWorkspace, loading } = useWorkspace();
  const [open, setOpen] = useState(false);

  if (loading) {
    return <div className="h-6 w-24 rounded bg-border/60 animate-pulse" />;
  }

  if (workspaces.length === 0) {
    return (
      <span className="text-[11px] text-muted-light">No workspaces</span>
    );
  }

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center gap-1.5 rounded-md border border-border/60 px-2.5 py-1 text-[11px] font-medium transition-colors hover:border-border hover:bg-card-hover"
      >
        <span className="inline-block h-2 w-2 rounded-full bg-primary" />
        {activeWorkspace?.name || 'Select workspace'}
        <svg className="h-3 w-3 text-muted-light" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute left-0 top-full z-50 mt-1 min-w-[180px] rounded-lg border border-border/60 bg-card p-1 shadow-lg">
            {workspaces.map((ws) => (
              <button
                key={ws.id}
                onClick={() => {
                  setActiveWorkspace(ws);
                  setOpen(false);
                }}
                className={`flex w-full items-center gap-2 rounded-md px-3 py-2 text-left text-[11px] transition-colors ${
                  activeWorkspace?.id === ws.id
                    ? 'bg-primary/8 text-primary font-medium'
                    : 'text-muted hover:bg-card-hover hover:text-foreground'
                }`}
              >
                <span
                  className={`inline-block h-1.5 w-1.5 rounded-full ${
                    activeWorkspace?.id === ws.id ? 'bg-primary' : 'bg-muted-light'
                  }`}
                />
                {ws.name}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
