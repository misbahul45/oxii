import type { AgentInfo, HealthCheck, SystemStatus } from '@/lib/types/api'

type RawRecord = Record<string, unknown>

export type ProbeResult = { ok: true; data: unknown } | { ok: false; status: number; code: string }

function asRecord(value: unknown): RawRecord | null {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return null
  return value as RawRecord
}

function readFirstString(record: RawRecord | null, keys: string[], maxLength = 80): string | null {
  if (!record) return null
  for (const key of keys) {
    const value = record[key]
    if (typeof value === 'string' && value.trim().length > 0) {
      return value.trim().slice(0, maxLength)
    }
  }
  return null
}

function readFirstBoolean(record: RawRecord | null, keys: string[]): boolean | null {
  if (!record) return null
  for (const key of keys) {
    const value = record[key]
    if (typeof value === 'boolean') return value
  }
  return null
}

function normalizeStatusToken(value: string): HealthCheck['status'] {
  const token = value.toLowerCase()
  if (['ok', 'ready', 'healthy', 'up', 'connected', 'available'].includes(token)) return 'ok'
  if (['degraded', 'warning', 'starting'].includes(token)) return 'degraded'
  if (
    ['down', 'unavailable', 'disconnected', 'failed', 'error', 'not_ready', 'unhealthy'].includes(
      token,
    )
  ) {
    return 'unavailable'
  }
  return 'unknown'
}

function parseCheckValue(value: unknown): HealthCheck {
  if (typeof value === 'string') return { status: normalizeStatusToken(value) }
  if (typeof value === 'boolean') return { status: value ? 'ok' : 'unavailable' }
  const record = asRecord(value)
  if (!record) return { status: 'unknown' }
  const status = readFirstString(record, ['status', 'state'])
  const message = readFirstString(record, ['message', 'detail', 'error'], 160)
  return {
    status: status ? normalizeStatusToken(status) : 'unknown',
    ...(message ? { message } : {}),
  }
}

function extractCheck(readyData: unknown, keys: string[]): HealthCheck {
  const readyRecord = asRecord(readyData)
  if (!readyRecord) return { status: 'unknown' }
  const checksRecord = asRecord(readyRecord.checks)
  for (const key of keys) {
    if (checksRecord && key in checksRecord) return parseCheckValue(checksRecord[key])
    if (key in readyRecord) return parseCheckValue(readyRecord[key])
  }
  return { status: 'unknown' }
}

function parseEnvironment(probe: ProbeResult, fallback: string): string {
  if (probe.ok) {
    const record = asRecord(probe.data)
    const value = readFirstString(record, ['environment', 'app_env', 'env'], 32)
    if (value && /^[a-z0-9_-]+$/i.test(value)) return value
  }
  return /^[a-z0-9_-]+$/i.test(fallback) ? fallback : 'unknown'
}

function parseVersion(systemData: unknown, fallback: string): string {
  const record = asRecord(systemData)
  const value = readFirstString(record, ['app_version', 'version'], 32)
  if (value && /^[0-9A-Za-z.+_-]+$/.test(value)) return value
  return fallback
}

export function buildSystemStatus(input: {
  health: ProbeResult
  ready: ProbeResult
  system: ProbeResult
  fallback: { environment: string; appVersion: string }
}): SystemStatus {
  const healthRecord = input.health.ok ? asRecord(input.health.data) : null
  const healthStatus = input.health.ok
    ? normalizeStatusToken(readFirstString(healthRecord, ['status']) ?? 'ok')
    : 'unavailable'
  const api: HealthCheck = {
    status: healthStatus,
    ...(input.health.ok ? {} : { message: 'API liveness probe failed' }),
  }

  const readyData = input.ready.ok ? input.ready.data : null
  const database: HealthCheck = input.ready.ok
    ? extractCheck(readyData, ['database', 'db', 'postgres', 'postgresql'])
    : { status: 'unavailable', message: 'Readiness probe failed' }
  const redis: HealthCheck = input.ready.ok
    ? extractCheck(readyData, ['redis', 'cache'])
    : { status: 'unavailable', message: 'Readiness probe failed' }

  const systemRecord = input.system.ok ? asRecord(input.system.data) : null
  const llmRecord = asRecord(systemRecord?.llm)
  const aiRecord = asRecord(systemRecord?.ai)
  const dispatchRecord = asRecord(systemRecord?.dispatch)

  const provider =
    readFirstString(systemRecord, ['llm_provider']) ??
    readFirstString(aiRecord, ['provider']) ??
    readFirstString(llmRecord, ['provider']) ??
    'unknown'
  const model =
    readFirstString(systemRecord, ['llm_model']) ??
    readFirstString(aiRecord, ['model']) ??
    readFirstString(llmRecord, ['model']) ??
    'unknown'
  const explicitMock =
    readFirstBoolean(aiRecord, ['mock']) ??
    readFirstBoolean(llmRecord, ['mock']) ??
    readFirstBoolean(systemRecord, ['llm_mock'])
  const mock = explicitMock ?? provider.toLowerCase() === 'mock'

  const dispatchProvider =
    readFirstString(systemRecord, ['job_dispatch_provider']) ??
    readFirstString(dispatchRecord, ['provider']) ??
    'unknown'

  const checks = [api, database, redis]
  let overall: SystemStatus['status'] = 'ok'
  if (api.status === 'unavailable') overall = 'unavailable'
  else if (checks.some((check) => check.status !== 'ok')) overall = 'degraded'

  const environmentSource = input.system.ok
    ? input.system
    : ({
        ok: input.health.ok,
        data: input.health.ok ? input.health.data : undefined,
      } as ProbeResult)

  return {
    status: overall,
    environment: parseEnvironment(environmentSource, input.fallback.environment),
    app_version: parseVersion(
      input.system.ok ? input.system.data : null,
      input.fallback.appVersion,
    ),
    checks: { api, database, redis },
    ai: { provider, model, mock },
    dispatch: { provider: dispatchProvider },
  }
}

export function normalizeAgents(raw: unknown): AgentInfo[] {
  const record = asRecord(raw)
  let list: unknown = raw
  if (record) {
    if (Array.isArray(record.items)) list = record.items
    else if (Array.isArray(record.agents)) list = record.agents
    else list = []
  }
  if (!Array.isArray(list)) return []
  const agents: AgentInfo[] = []
  for (const [index, entry] of list.entries()) {
    const item = asRecord(entry)
    if (!item) continue
    const id = readFirstString(item, ['id', 'agent_id', 'name'], 80) ?? `agent-${index}`
    const name = readFirstString(item, ['name', 'display_name', 'id'], 80) ?? id
    const description = readFirstString(item, ['description'], 240)
    const model = readFirstString(item, ['model'], 80)
    const enabledValue = item.enabled
    agents.push({
      id,
      name,
      ...(description ? { description } : {}),
      ...(model ? { model } : {}),
      ...(typeof enabledValue === 'boolean' ? { enabled: enabledValue } : {}),
    })
  }
  return agents.slice(0, 50)
}
