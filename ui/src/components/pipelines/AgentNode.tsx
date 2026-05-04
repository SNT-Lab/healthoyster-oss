'use client';

import { Handle, Position } from 'reactflow';
import type { NodeProps } from 'reactflow';

type AgentNodeData = {
  label: string;
  agent_name: string;
};

export default function AgentNode({ data }: NodeProps<AgentNodeData>) {
  return (
    <div className="rounded-xl border border-border/60 bg-card px-5 py-3 shadow-sm min-w-[140px] text-center">
      <Handle type="target" position={Position.Top} className="!bg-primary" />
      <p className="text-[10px] font-medium uppercase tracking-[0.15em] text-primary">
        {data.agent_name}
      </p>
      <p className="mt-0.5 text-xs font-semibold text-foreground">{data.label}</p>
      <Handle type="source" position={Position.Bottom} className="!bg-primary" />
    </div>
  );
}
