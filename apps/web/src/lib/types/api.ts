export type JobStatus =
  | 'queued'
  | 'dispatching'
  | 'running'
  | 'awaiting_approval'
  | 'retrying'
  | 'completed'
  | 'failed'
  | 'cancelled'
  | 'dispatch_failed'

export type JobError = {
  code: string
  message: string
}

export type JobCheckpoint = {
  thread_id: string
  graph_version: string
  run_id?: string | null
  status?: string | null
}

export type JobTiming = {
  duration_ms?: number | null
  attempt_count: number
  max_attempts: number
}

export type JobDetail = {
  job_id: string
  task: string
  job_type: string
  status: JobStatus
  attempt_count: number
  max_attempts: number
  created_at: string
  updated_at: string
  started_at?: string | null
  completed_at?: string | null
  result: Record<string, unknown> | null
  error: JobError | null
  checkpoint?: JobCheckpoint | null
  timing?: JobTiming | null
}

export type JobListData = {
  items: JobDetail[]
  page: number
  page_size: number
  total: number
}

export type JobEventItem = {
  event_id: string
  job_id: string
  event_type: string
  workflow_node?: string | null
  message?: string | null
  payload: Record<string, unknown> | null
  created_at: string
}

export type JobEventsData = {
  items: JobEventItem[]
}

export type JobSummaryData = {
  total: number
  by_status: Record<string, number>
  active: number
  completed: number
  failed: number
}

export type JobAcceptedData = {
  job_id: string
  status: JobStatus
}

export type JobListQuery = {
  page?: number
  page_size?: number
  status?: JobStatus | null
}

export type HealthCheck = {
  status: 'ok' | 'degraded' | 'unavailable' | 'unknown'
  message?: string
}

export type SystemStatus = {
  status: 'ok' | 'degraded' | 'unavailable' | 'unknown'
  environment: string
  app_version: string
  checks: {
    api: HealthCheck
    database: HealthCheck
    redis: HealthCheck
  }
  ai: {
    provider: string
    model: string
    mock: boolean
  }
  dispatch: {
    provider: string
  }
}

export type AgentInfo = {
  id: string
  name: string
  description?: string | null
  model?: string | null
  enabled?: boolean | null
}

export type AgentListData = {
  items: AgentInfo[]
}

export type ApiErrorEnvelope = {
  error: {
    code: string
    message: string
  }
  request_id: string
}

export type ApiSuccessEnvelope<T> = {
  data: T
  request_id: string
}

export type PublicUser = {
  id: string
  tenant_id: string
  email: string
  role: string
}
