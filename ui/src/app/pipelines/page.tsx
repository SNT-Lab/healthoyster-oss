import { serverApi } from '@/lib/api';
import Link from 'next/link';

export const dynamic = 'force-dynamic';

export default async function PipelinesPage() {
  let pipelines: Awaited<ReturnType<typeof serverApi.listPipelines>> = [];

  try {
    pipelines = await serverApi.listPipelines();
  } catch {
    // Backend may be unreachable
  }

  return (
    <div>
      <section className="border-b border-border/60 bg-hero-bg">
        <div className="mx-auto max-w-7xl px-6 py-16">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-primary">Orchestration</p>
          <h1 className="mt-3 text-3xl font-bold tracking-tight">Pipelines</h1>
          <p className="mt-2 max-w-lg text-sm text-muted">
            Visual drag-and-drop pipelines. Connect agents in sequence to automate multi-step workflows.
          </p>
          <div className="mt-6">
            <Link
              href="/pipelines/new"
              className="rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-dark"
            >
              New Pipeline
            </Link>
          </div>
        </div>
      </section>

      <div className="mx-auto max-w-7xl px-6 py-12">
        {pipelines.length === 0 ? (
          <div className="rounded-xl border border-border/60 bg-card py-16 text-center">
            <p className="text-sm text-muted">No pipelines yet.</p>
            <Link
              href="/pipelines/new"
              className="mt-4 inline-block rounded-lg border border-border/60 px-5 py-2.5 text-sm transition-colors hover:bg-card"
            >
              Create your first pipeline
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {pipelines.map((pipeline) => (
              <Link key={pipeline.id} href={`/pipelines/${pipeline.id}`}>
                <div className="rounded-xl border border-border/60 bg-card p-6 transition-all hover:border-border hover:shadow-sm">
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0 flex-1">
                      <h2 className="text-sm font-semibold">{pipeline.name}</h2>
                      {pipeline.description && (
                        <p className="mt-1 text-xs text-muted line-clamp-1">{pipeline.description}</p>
                      )}
                      <div className="mt-3 flex items-center gap-4 text-[11px] text-muted-light">
                        <span>{pipeline.steps.length} step{pipeline.steps.length !== 1 ? 's' : ''}</span>
                        <span>Created {new Date(pipeline.created_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
