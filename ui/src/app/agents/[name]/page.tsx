import { notFound } from 'next/navigation';
import { serverApi, ApiRequestError } from '@/lib/api';
import AgentDetailTabs from '@/components/agents/AgentDetailTabs';

export const dynamic = 'force-dynamic';

export default async function AgentDetailPage({ params }: { params: Promise<{ name: string }> }) {
  const { name } = await params;

  let agent: Awaited<ReturnType<typeof serverApi.getAgent>>;
  let auditLogs: Awaited<ReturnType<typeof serverApi.listAuditLogs>> = [];
  let skillMd = '';

  try {
    agent = await serverApi.getAgent(name);
  } catch (err) {
    if (err instanceof ApiRequestError && err.status === 404) {
      notFound();
    }
    throw err;
  }

  try {
    auditLogs = await serverApi.listAuditLogs({ agent: name, limit: 10 });
  } catch {
    // Non-critical
  }

  try {
    skillMd = (await serverApi.getSkillMd(name)).content;
  } catch {
    // Non-critical
  }

  return <AgentDetailTabs agent={agent} initialSkillMd={skillMd} auditLogs={auditLogs} />;
}
