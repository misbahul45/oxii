import { z } from 'zod'

export const jobStatusSchema = z.enum([
  'queued',
  'dispatching',
  'running',
  'awaiting_approval',
  'retrying',
  'completed',
  'failed',
  'cancelled',
  'dispatch_failed',
])

const jobErrorSchema = z.object({ code: z.string(), message: z.string() })
const jobCheckpointSchema = z.object({
  thread_id: z.string(),
  graph_version: z.string(),
  run_id: z.string().nullable().optional(),
  status: z.string().nullable().optional(),
})
const jobTimingSchema = z.object({
  duration_ms: z.number().nullable().optional(),
  attempt_count: z.number(),
  max_attempts: z.number(),
})

export const jobDetailSchema = z.object({
  job_id: z.string(),
  task: z.string(),
  job_type: z.string(),
  status: jobStatusSchema,
  attempt_count: z.number(),
  max_attempts: z.number(),
  created_at: z.string(),
  updated_at: z.string(),
  started_at: z.string().nullable().optional(),
  completed_at: z.string().nullable().optional(),
  result: z.record(z.string(), z.unknown()).nullable(),
  error: jobErrorSchema.nullable(),
  checkpoint: jobCheckpointSchema.nullable().optional(),
  timing: jobTimingSchema.nullable().optional(),
})

export const jobListSchema = z.object({
  items: z.array(jobDetailSchema),
  page: z.number(),
  page_size: z.number(),
  total: z.number(),
})

export const jobEventsSchema = z.object({
  items: z.array(
    z.object({
      event_id: z.string(),
      job_id: z.string(),
      event_type: z.string(),
      workflow_node: z.string().nullable().optional(),
      message: z.string().nullable().optional(),
      payload: z.record(z.string(), z.unknown()).nullable(),
      created_at: z.string(),
    }),
  ),
})

export const jobSummarySchema = z.object({
  total: z.number(),
  by_status: z.record(z.string(), z.number()),
  active: z.number(),
  completed: z.number(),
  failed: z.number(),
})

export const jobAcceptedSchema = z.object({ job_id: z.string(), status: jobStatusSchema })
export const agentListSchema = z.object({
  items: z.array(
    z.object({
      id: z.string(),
      name: z.string(),
      description: z.string().nullable().optional(),
      model: z.string().nullable().optional(),
      enabled: z.boolean().nullable().optional(),
    }),
  ),
})

const healthCheckSchema = z.object({
  status: z.enum(['ok', 'degraded', 'unavailable', 'unknown']),
  message: z.string().optional(),
})
export const systemStatusSchema = z.object({
  status: z.enum(['ok', 'degraded', 'unavailable', 'unknown']),
  environment: z.string(),
  app_version: z.string(),
  checks: z.object({ api: healthCheckSchema, database: healthCheckSchema, redis: healthCheckSchema }),
  ai: z.object({ provider: z.string(), model: z.string(), mock: z.boolean() }),
  dispatch: z.object({ provider: z.string() }),
})

export type JobStatus = z.infer<typeof jobStatusSchema>
export type JobDetail = z.infer<typeof jobDetailSchema>
export type JobListData = z.infer<typeof jobListSchema>
export type JobEventItem = z.infer<typeof jobEventsSchema>['items'][number]
export type JobEventsData = z.infer<typeof jobEventsSchema>
export type JobSummaryData = z.infer<typeof jobSummarySchema>
export type JobAcceptedData = z.infer<typeof jobAcceptedSchema>
export type AgentInfo = z.infer<typeof agentListSchema>['items'][number]
export type AgentListData = z.infer<typeof agentListSchema>
export type SystemStatus = z.infer<typeof systemStatusSchema>

export type ApiSuccessEnvelope<T> = { data: T; request_id: string }
export type JobListQuery = { page?: number; page_size?: number; status?: JobStatus }
export type RequestOptions = { signal?: AbortSignal }

export class BffError extends Error {
  readonly status: number
  readonly code: string

  constructor(input: { status: number; code: string; message: string }) {
    super(input.message)
    this.name = 'BffError'
    this.status = input.status
    this.code = input.code
  }
}

type ErrorEnvelope = { error?: { code?: unknown; message?: unknown } }
type Schema<T> = z.ZodType<T>

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function extractError(payload: unknown): { code: string; message: string } {
  const envelope: ErrorEnvelope = isRecord(payload) ? payload : {}
  const code =
    typeof envelope.error?.code === 'string' && /^[A-Z0-9_]+$/.test(envelope.error.code)
      ? envelope.error.code
      : 'REQUEST_FAILED'
  const message =
    typeof envelope.error?.message === 'string' && envelope.error.message.trim().length > 0
      ? envelope.error.message.trim()
      : 'Request failed. Please try again.'
  return { code, message }
}

async function request<T>(
  path: string,
  schema: Schema<T>,
  options: { method?: 'GET' | 'POST'; body?: unknown; headers?: Record<string, string>; signal?: AbortSignal } = {},
): Promise<T> {
  const headers = new Headers({ Accept: 'application/json', ...options.headers })
  if (options.body !== undefined) headers.set('Content-Type', 'application/json')

  let response: Response
  try {
    response = await fetch(path, {
      method: options.method ?? 'GET',
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      credentials: 'same-origin',
      cache: 'no-store',
      signal: options.signal,
    })
  } catch (error) {
    if (options.signal?.aborted) throw error
    throw new BffError({
      status: 503,
      code: 'NETWORK_ERROR',
      message: 'Unable to reach the OXII server. Check your connection and try again.',
    })
  }

  let payload: unknown = null
  try {
    payload = await response.json()
  } catch {
    payload = null
  }

  if (!response.ok) {
    const { code, message } = extractError(payload)
    throw new BffError({ status: response.status, code, message })
  }

  const data = isRecord(payload) && 'data' in payload ? payload.data : payload
  const parsed = schema.safeParse(data)
  if (!parsed.success) {
    throw new BffError({
      status: 502,
      code: 'INVALID_RESPONSE',
      message: 'The OXII server returned an invalid response.',
    })
  }
  return parsed.data
}

export function listJobs(input: JobListQuery & RequestOptions = {}): Promise<JobListData> {
  const query = new URLSearchParams()
  if (input.page !== undefined) query.set('page', String(input.page))
  if (input.page_size !== undefined) query.set('page_size', String(input.page_size))
  if (input.status !== undefined) query.set('status', input.status)
  const suffix = query.size > 0 ? `?${query.toString()}` : ''
  return request(`/api/jobs${suffix}`, jobListSchema, { signal: input.signal })
}

export function getJob(input: { id: string } & RequestOptions): Promise<JobDetail> {
  return request(`/api/jobs/${encodeURIComponent(input.id)}`, jobDetailSchema, {
    signal: input.signal,
  })
}

export function createJob(
  input: { task: string; idempotencyKey?: string } & RequestOptions,
): Promise<JobAcceptedData> {
  return request('/api/jobs', jobAcceptedSchema, {
    method: 'POST',
    body: { task: input.task },
    headers: { 'Idempotency-Key': input.idempotencyKey ?? crypto.randomUUID() },
    signal: input.signal,
  })
}

export function getJobEvents(input: { id: string } & RequestOptions): Promise<JobEventsData> {
  return request(`/api/jobs/${encodeURIComponent(input.id)}/events`, jobEventsSchema, {
    signal: input.signal,
  })
}

export function getJobSummary(options: RequestOptions = {}): Promise<JobSummaryData> {
  return request('/api/jobs/summary', jobSummarySchema, { signal: options.signal })
}

export function getSystemStatus(options: RequestOptions = {}): Promise<SystemStatus> {
  return request('/api/system/status', systemStatusSchema, { signal: options.signal })
}

export function getAgents(options: RequestOptions = {}): Promise<AgentListData> {
  return request('/api/agents', agentListSchema, { signal: options.signal })
}

export const api = {
  listJobs,
  getJob,
  createJob,
  getJobEvents,
  getJobSummary,
  getSystemStatus,
  getAgents,
}

export default api
