'use client';

import { useParams, useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';

import PipelineCanvas from '@/components/pipelines/PipelineCanvas';
import { clientApi } from '@/lib/api';
import type { Agent, Pipeline, PipelineEdge, PipelineStep } from '@/lib/types';

export default function PipelineDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [pipeline, setPipeline] = useState<Pipeline | null>(null);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([clientApi.getPipeline(id), clientApi.listAgents()])
      .then(([p, a]) => {
        setPipeline(p);
        setAgents(a);
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load'));
  }, [id]);

  const handleSave = async (name: string, steps: PipelineStep[], edges: PipelineEdge[]) => {
    setSaving(true);
    setError(null);
    try {
      await clientApi.updatePipeline(id, {
        name,
        description: pipeline?.description ?? '',
        steps,
        edges,
      });
      router.push('/pipelines');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed');
      setSaving(false);
    }
  };

  if (!pipeline) {
    return (
      <div className="flex h-[calc(100vh-3.5rem)] items-center justify-center">
        {error ? (
          <p className="text-sm text-red-500">{error}</p>
        ) : (
          <p className="text-sm text-muted">Loading…</p>
        )}
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col">
      {error && (
        <div className="border-b border-red-500/20 bg-red-500/5 px-6 py-2 text-xs text-red-500">
          {error}
        </div>
      )}
      <PipelineCanvas
        initialSteps={pipeline.steps}
        initialEdges={pipeline.edges}
        availableAgents={agents}
        pipelineName={pipeline.name}
        pipelineId={id}
        onSave={handleSave}
        saving={saving}
      />
    </div>
  );
}
