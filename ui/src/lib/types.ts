export interface Agent {
  name: string;
  description: string | null;
  version: string;
  is_active: boolean;
  last_heartbeat: string | null;
  skills: string[];
  mode?: string;
}

export interface AgentDetail extends Agent {
  agent_card: Record<string, unknown> | null;
  policy: Record<string, unknown> | null;
}

export interface SandboxConfig {
  memory_mb: number;
  cpu_limit: number;
  read_only_fs: boolean;
  no_new_privileges: boolean;
  capabilities: string[];
  network_mode: string;
}

export interface AgentCreateRequest {
  name: string;
  description: string;
  model_provider: string;
  system_prompt: string;
  tools: string[];
  skills: string[];
  sandbox: SandboxConfig;
}

export interface AgentCreateResponse {
  status: string;
  agent: string;
  directory: string;
  deploy_required: boolean;
  message: string;
  generated_files: Record<string, string>;
}

export interface TaskSubmission {
  task?: string;
  agent?: string;
  input?: Record<string, unknown>;
  workspace_id?: string;
}

export interface TaskResult {
  task_id: string;
  status: string;
  agent: string | null;
  output: Record<string, unknown> | null;
  error: string | null;
  audit_log_ids: string[];
}

export interface AuditLogEntry {
  id: string;
  timestamp: string;
  source_agent: string;
  dest_agent: string | null;
  task_id: string;
  action: string;
  content_hash: string;
  verdict: string;
  policy_version: string;
  details: Record<string, unknown> | null;
}

export interface AuditVerifyResult {
  valid: boolean;
  log_id?: string;
  stored_hash?: string;
  computed_hash?: string;
  hash_match?: boolean;
  reason?: string;
}

export interface HealthStatus {
  status: string;
  service: string;
  version: string;
}

export interface Workspace {
  id: string;
  name: string;
  slug: string;
  owner_id: string;
  created_at: string;
}

export interface ApiError {
  detail: string;
}

export interface PipelineStep {
  id: string;
  agent_name: string;
  label: string;
  position_x: number;
  position_y: number;
}

export interface PipelineEdge {
  id: string;
  source_step_id: string;
  target_step_id: string;
}

export interface Pipeline {
  id: string;
  name: string;
  description: string | null;
  workspace_id: string | null;
  steps: PipelineStep[];
  edges: PipelineEdge[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PipelineCreateRequest {
  name: string;
  description: string;
  workspace_id?: string;
  steps: PipelineStep[];
  edges: PipelineEdge[];
}

export interface SkillItem {
  name: string;
  description: string;
  tags: string[];
}

export interface TaskRecord {
  id: string;
  task_id: string;
  agent_name: string;
  status: string;
  input_summary: string | null;
  output: Record<string, unknown> | null;
  error: string | null;
  audit_log_ids: string[];
  pipeline_id: string | null;
  pipeline_name: string | null;
  created_at: string;
}
