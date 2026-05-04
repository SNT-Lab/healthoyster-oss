'use client';

import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';

import PipelineCanvas from '@/components/pipelines/PipelineCanvas';
import { clientApi } from '@/lib/api';
import type { Agent, PipelineEdge, PipelineStep } from '@/lib/types';

export default function NewPipelinePage() {
  const router = useRouter();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    clientApi.listAgents().then(setAgents).catch(() => {});
  }, []);

  const handleSave = async (name: string, steps: PipelineStep[], edges: PipelineEdge[]) => {
    setSaving(true);
    setError(null);
    try {
      await clientApi.createPipeline({ name, description: '', steps, edges });
      router.push('/pipelines');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed');
      setSaving(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col">
      {error && (
        <div className="border-b border-red-500/20 bg-red-500/5 px-6 py-2 text-xs text-red-500">
          {error}
        </div>
      )}
      <PipelineCanvas
        availableAgents={agents}
        onSave={handleSave}
        saving={saving}
      />
    </div>
  );
}
