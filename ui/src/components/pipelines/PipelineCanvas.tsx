'use client';

import 'reactflow/dist/style.css';

import { useCallback, useMemo, useState } from 'react';
import ReactFlow, {
  addEdge,
  Background,
  Controls,
  MiniMap,
  ReactFlowProvider,
  useEdgesState,
  useNodesState,
  useReactFlow,
} from 'reactflow';
import type { Connection, Edge, Node } from 'reactflow';

import AgentNode from './AgentNode';
import PipelineSidebar from './PipelineSidebar';
import type { Agent, PipelineEdge, PipelineStep } from '@/lib/types';

interface PipelineCanvasProps {
  initialSteps?: PipelineStep[];
  initialEdges?: PipelineEdge[];
  availableAgents: Agent[];
  pipelineName?: string;
  pipelineId?: string;
  onSave: (name: string, steps: PipelineStep[], edges: PipelineEdge[]) => Promise<void>;
  saving?: boolean;
}

function stepsToNodes(steps: PipelineStep[]): Node[] {
  return steps.map((s) => ({
    id: s.id,
    type: 'agentNode',
    position: { x: s.position_x, y: s.position_y },
    data: { label: s.label, agent_name: s.agent_name },
  }));
}

function edgesToRFEdges(edges: PipelineEdge[]): Edge[] {
  return edges.map((e) => ({
    id: e.id,
    source: e.source_step_id,
    target: e.target_step_id,
  }));
}

function CanvasInner({
  initialSteps = [],
  initialEdges = [],
  availableAgents,
  pipelineName: initialName = '',
  pipelineId,
  onSave,
  saving = false,
}: PipelineCanvasProps) {
  const [nodes, setNodes, onNodesChange] = useNodesState(stepsToNodes(initialSteps));
  const [edges, setEdges, onEdgesChange] = useEdgesState(edgesToRFEdges(initialEdges));
  const [name, setName] = useState(initialName);
  const [runResults, setRunResults] = useState<unknown[] | null>(null);
  const [running, setRunning] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const { screenToFlowPosition } = useReactFlow();
  const nodeTypes = useMemo(() => ({ agentNode: AgentNode }), []);

  const onConnect = useCallback(
    (connection: Connection) => setEdges((eds) => addEdge(connection, eds)),
    [setEdges]
  );

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      const agentName = e.dataTransfer.getData('agentName');
      if (!agentName) return;

      const position = screenToFlowPosition({ x: e.clientX, y: e.clientY });
      const id = crypto.randomUUID();
      const newNode: Node = {
        id,
        type: 'agentNode',
        position,
        data: { label: agentName, agent_name: agentName },
      };
      setNodes((nds) => [...nds, newNode]);
    },
    [screenToFlowPosition, setNodes]
  );

  const handleSave = async () => {
    const steps: PipelineStep[] = nodes.map((n) => ({
      id: n.id,
      agent_name: n.data.agent_name as string,
      label: n.data.label as string,
      position_x: n.position.x,
      position_y: n.position.y,
    }));
    const pipelineEdges: PipelineEdge[] = edges.map((e) => ({
      id: e.id,
      source_step_id: e.source,
      target_step_id: e.target,
    }));
    await onSave(name, steps, pipelineEdges);
  };

  const handleRun = async () => {
    if (!pipelineId) return;
    setRunning(true);
    setRunError(null);
    setRunResults(null);
    try {
      const { clientApi } = await import('@/lib/api');
      const res = await clientApi.runPipeline(pipelineId);
      setRunResults(res.results);
    } catch (err) {
      setRunError(err instanceof Error ? err.message : 'Run failed');
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="flex h-full flex-col">
      {/* Top bar */}
      <div className="flex items-center gap-3 border-b border-border/60 bg-card px-4 py-3">
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Pipeline name…"
          className="flex-1 rounded-lg border border-border/60 bg-background px-3 py-1.5 text-sm outline-none focus:border-primary"
        />
        {pipelineId && (
          <button
            onClick={handleRun}
            disabled={running}
            className="rounded-lg border border-border/60 px-4 py-1.5 text-xs font-medium transition-colors hover:bg-primary/10 disabled:opacity-50"
          >
            {running ? 'Running…' : 'Run'}
          </button>
        )}
        <button
          onClick={handleSave}
          disabled={saving || !name.trim()}
          className="rounded-lg bg-primary px-4 py-1.5 text-xs font-medium text-white transition-colors hover:bg-primary-dark disabled:opacity-50"
        >
          {saving ? 'Saving…' : 'Save'}
        </button>
      </div>

      {/* Canvas area */}
      <div className="flex flex-1 overflow-hidden">
        <PipelineSidebar agents={availableAgents} />
        <div className="flex-1" onDragOver={onDragOver} onDrop={onDrop}>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            nodeTypes={nodeTypes}
            fitView
          >
            <Background />
            <Controls />
            <MiniMap />
          </ReactFlow>
        </div>
      </div>

      {/* Run results */}
      {(runResults || runError) && (
        <div className="border-t border-border/60 bg-card p-4 max-h-64 overflow-y-auto">
          <p className="text-[10px] font-medium uppercase tracking-[0.2em] text-muted mb-2">Run Results</p>
          {runError && <p className="text-xs text-red-500">{runError}</p>}
          {runResults && (
            <pre className="text-xs font-mono text-foreground whitespace-pre-wrap">
              {JSON.stringify(runResults, null, 2)}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}

export default function PipelineCanvas(props: PipelineCanvasProps) {
  return (
    <ReactFlowProvider>
      <CanvasInner {...props} />
    </ReactFlowProvider>
  );
}
