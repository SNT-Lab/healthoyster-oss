import type {
  Agent,
  AgentCreateRequest,
  AgentCreateResponse,
  AgentDetail,
  AuditLogEntry,
  AuditVerifyResult,
  HealthStatus,
  Pipeline,
  PipelineCreateRequest,
  SandboxConfig,
  SkillItem,
  TaskRecord,
  TaskResult,
  TaskSubmission,
  Workspace,
} from './types';

function getBaseUrl(server = false): string {
  if (server && process.env.API_URL) {
    return process.env.API_URL;
  }
  // If a build-time URL was embedded, use it
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL;
  }
  // In the browser, proxy through the Next.js server — avoids CORS and
  // removes the requirement to embed the API URL at Docker build time.
  if (typeof window !== 'undefined') {
    return '/api/proxy';
  }
  return 'http://localhost:8000';
}

class ApiClient {
  private baseUrl: string;

  constructor(server = false) {
    this.baseUrl = getBaseUrl(server);
  }

  private async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const url = `${this.baseUrl}${path}`;
    const res = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    });

    if (!res.ok) {
      const body = await res.json().catch(() => ({ detail: res.statusText }));
      throw new ApiRequestError(res.status, body.detail || res.statusText);
    }

    return res.json();
  }

  async health(): Promise<HealthStatus> {
    return this.request('/api/v1/health');
  }

  async listAgents(workspaceId?: string): Promise<Agent[]> {
    const qs = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : '';
    return this.request(`/api/v1/agents${qs}`);
  }

  async getAgent(name: string): Promise<AgentDetail> {
    return this.request(`/api/v1/agents/${encodeURIComponent(name)}`);
  }

  async updateSandboxConfig(agentName: string, config: SandboxConfig): Promise<{ status: string }> {
    return this.request(`/api/v1/agents/${encodeURIComponent(agentName)}/sandbox`, {
      method: 'PATCH',
      body: JSON.stringify(config),
    });
  }

  async createAgent(data: AgentCreateRequest): Promise<AgentCreateResponse> {
    return this.request('/api/v1/agents/create', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async reloadAgent(agentName: string): Promise<{ status: string }> {
    return this.request(`/api/v1/agents/${encodeURIComponent(agentName)}/reload`, {
      method: 'POST',
    });
  }

  async submitTask(submission: TaskSubmission): Promise<TaskResult> {
    return this.request('/api/v1/tasks', {
      method: 'POST',
      body: JSON.stringify(submission),
    });
  }

  async listAuditLogs(params?: {
    task_id?: string;
    agent?: string;
    verdict?: string;
    workspace_id?: string;
    limit?: number;
    offset?: number;
  }): Promise<AuditLogEntry[]> {
    const searchParams = new URLSearchParams();
    if (params?.task_id) searchParams.set('task_id', params.task_id);
    if (params?.agent) searchParams.set('agent', params.agent);
    if (params?.verdict) searchParams.set('verdict', params.verdict);
    if (params?.workspace_id) searchParams.set('workspace_id', params.workspace_id);
    if (params?.limit) searchParams.set('limit', String(params.limit));
    if (params?.offset) searchParams.set('offset', String(params.offset));

    const qs = searchParams.toString();
    return this.request(`/api/v1/audit${qs ? `?${qs}` : ''}`);
  }

  async verifyAuditLog(logId: string): Promise<AuditVerifyResult> {
    return this.request(`/api/v1/audit/verify/${encodeURIComponent(logId)}`);
  }

  async listWorkspaces(userId?: string): Promise<Workspace[]> {
    const qs = userId ? `?user_id=${encodeURIComponent(userId)}` : '';
    return this.request(`/api/v1/workspaces${qs}`);
  }

  async createWorkspace(name: string, ownerId: string, slug?: string): Promise<Workspace> {
    return this.request(`/api/v1/workspaces?owner_id=${encodeURIComponent(ownerId)}`, {
      method: 'POST',
      body: JSON.stringify({ name, slug }),
    });
  }

  async getWorkspace(workspaceId: string): Promise<Workspace & { members: { user_id: string; role: string }[] }> {
    return this.request(`/api/v1/workspaces/${encodeURIComponent(workspaceId)}`);
  }

  async listPipelines(workspaceId?: string): Promise<Pipeline[]> {
    const qs = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : '';
    return this.request(`/api/v1/pipelines${qs}`);
  }

  async createPipeline(data: PipelineCreateRequest): Promise<Pipeline> {
    return this.request('/api/v1/pipelines', { method: 'POST', body: JSON.stringify(data) });
  }

  async getPipeline(id: string): Promise<Pipeline> {
    return this.request(`/api/v1/pipelines/${encodeURIComponent(id)}`);
  }

  async updatePipeline(id: string, data: PipelineCreateRequest): Promise<Pipeline> {
    return this.request(`/api/v1/pipelines/${encodeURIComponent(id)}`, { method: 'PUT', body: JSON.stringify(data) });
  }

  async deletePipeline(id: string): Promise<{ status: string }> {
    return this.request(`/api/v1/pipelines/${encodeURIComponent(id)}`, { method: 'DELETE' });
  }

  async runPipeline(id: string, task?: string): Promise<{ results: unknown[] }> {
    return this.request(`/api/v1/pipelines/${encodeURIComponent(id)}/run`, {
      method: 'POST',
      body: JSON.stringify({ task: task ?? '' }),
    });
  }

  async getSkillMd(agentName: string): Promise<{ content: string }> {
    return this.request(`/api/v1/agents/${encodeURIComponent(agentName)}/skill-md`);
  }

  async updateSkillMd(agentName: string, content: string): Promise<{ status: string }> {
    return this.request(`/api/v1/agents/${encodeURIComponent(agentName)}/skill-md`, {
      method: 'PUT', body: JSON.stringify({ content }),
    });
  }

  async updateSkills(agentName: string, skills: SkillItem[]): Promise<{ status: string }> {
    return this.request(`/api/v1/agents/${encodeURIComponent(agentName)}/skills`, {
      method: 'PUT', body: JSON.stringify({ skills }),
    });
  }

  async getAgentApiKeys(agentName: string): Promise<{ agent: string; keys: Record<string, string> }> {
    return this.request(`/api/v1/agents/${encodeURIComponent(agentName)}/api-keys`);
  }

  async updateAgentApiKeys(agentName: string, keys: Record<string, string>): Promise<{ agent: string; status: string; keys: Record<string, string> }> {
    return this.request(`/api/v1/agents/${encodeURIComponent(agentName)}/api-keys`, {
      method: 'PUT',
      body: JSON.stringify({ keys }),
    });
  }

  async listAllowedEmails(): Promise<{ emails: { id: string; email: string; added_by: string | null; created_at: string }[]; total: number; allowlist_active: boolean }> {
    return this.request('/api/v1/settings/allowed-emails');
  }

  async addAllowedEmail(email: string, added_by?: string): Promise<{ status: string; email: string }> {
    return this.request('/api/v1/settings/allowed-emails', {
      method: 'POST',
      body: JSON.stringify({ email, added_by }),
    });
  }

  async removeAllowedEmail(email: string): Promise<{ status: string; email: string }> {
    return this.request(`/api/v1/settings/allowed-emails/${encodeURIComponent(email)}`, {
      method: 'DELETE',
    });
  }

  async updateAdminCredentials(body: {
    current_password: string;
    new_username: string;
    new_password: string;
  }): Promise<{ status: string }> {
    return this.request('/api/v1/settings/admin-credentials', {
      method: 'PUT',
      body: JSON.stringify(body),
    });
  }

  async listTasks(params?: { limit?: number; pipeline_id?: string }): Promise<TaskRecord[]> {
    const searchParams = new URLSearchParams();
    if (params?.limit) searchParams.set('limit', String(params.limit));
    if (params?.pipeline_id) searchParams.set('pipeline_id', params.pipeline_id);
    const qs = searchParams.toString();
    return this.request(`/api/v1/tasks${qs ? `?${qs}` : ''}`);
  }
}

export class ApiRequestError extends Error {
  constructor(
    public status: number,
    public detail: string
  ) {
    super(`API Error ${status}: ${detail}`);
    this.name = 'ApiRequestError';
  }
}

export const serverApi = new ApiClient(true);
export const clientApi = new ApiClient(false);
