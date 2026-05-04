'use client';

import type { Agent } from '@/lib/types';

interface PipelineSidebarProps {
  agents: Agent[];
}

export default function PipelineSidebar({ agents }: PipelineSidebarProps) {
  return (
    <div className="flex w-56 shrink-0 flex-col border-r border-border/60 bg-card">
      <div className="border-b border-border/60 px-4 py-3">
        <p className="text-[10px] font-medium uppercase tracking-[0.2em] text-muted">Agents</p>
      </div>
      <div className="flex-1 overflow-y-auto p-3 space-y-1.5">
        {agents.length === 0 && (
          <p className="text-xs text-muted px-2 py-4 text-center">No agents available</p>
        )}
        {agents.map((agent) => (
          <div
            key={agent.name}
            draggable
            onDragStart={(e) => {
              e.dataTransfer.setData('agentName', agent.name);
              e.dataTransfer.effectAllowed = 'move';
            }}
            className="cursor-grab rounded-lg border border-border/60 bg-background px-3 py-2 transition-colors hover:border-primary/40 hover:bg-primary/5 active:cursor-grabbing"
          >
            <p className="text-xs font-medium text-foreground">{agent.name}</p>
            {agent.description && (
              <p className="mt-0.5 text-[11px] text-muted line-clamp-1">{agent.description}</p>
            )}
          </div>
        ))}
      </div>
      <div className="border-t border-border/60 px-4 py-3">
        <p className="text-[10px] text-muted-light">Drag agents onto the canvas to build your pipeline</p>
      </div>
    </div>
  );
}
