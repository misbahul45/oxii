import { describe, expect, it } from 'vitest'

import { buildSystemStatus, normalizeAgents } from './health-normalize'

const fallback = { environment: 'development', appVersion: '0.1.0' }

describe('buildSystemStatus', () => {
  it('reports healthy infrastructure from backend probes', () => {
    const status = buildSystemStatus({
      health: { ok: true, data: { status: 'ok' } },
      ready: { ok: true, data: { checks: { database: 'ok', redis: 'ok' } } },
      system: {
        ok: true,
        data: {
          environment: 'staging',
          app_version: '1.2.3',
          llm_provider: 'mock',
          llm_model: 'mock-oxii-reasoner-v1',
          job_dispatch_provider: 'local_test',
        },
      },
      fallback,
    })
    expect(status.status).toBe('ok')
    expect(status.checks.database.status).toBe('ok')
    expect(status.ai).toEqual({ provider: 'mock', model: 'mock-oxii-reasoner-v1', mock: true })
    expect(status.dispatch.provider).toBe('local_test')
    expect(status.app_version).toBe('1.2.3')
    expect(status.environment).toBe('staging')
  })

  it('degrades safely when probes fail', () => {
    const status = buildSystemStatus({
      health: { ok: false, status: 503, code: 'UPSTREAM_UNAVAILABLE' },
      ready: { ok: true, data: { database: { status: 'down' }, redis: 'connected' } },
      system: { ok: false, status: 500, code: 'UPSTREAM_ERROR' },
      fallback,
    })
    expect(status.status).toBe('unavailable')
    expect(status.checks.api.status).toBe('unavailable')
    expect(status.checks.database.status).toBe('unavailable')
    expect(status.checks.redis.status).toBe('ok')
    expect(status.ai.provider).toBe('unknown')
    expect(status.ai.mock).toBe(false)
    expect(status.app_version).toBe('0.1.0')
  })

  it('ignores unexpected payload shapes', () => {
    const status = buildSystemStatus({
      health: { ok: true, data: 'weird' },
      ready: { ok: true, data: null },
      system: { ok: true, data: [] },
      fallback,
    })
    expect(status.checks.database.status).toBe('unknown')
    expect(status.status).toBe('degraded')
  })
})

describe('normalizeAgents', () => {
  it('normalizes agent lists and drops invalid entries', () => {
    expect(
      normalizeAgents({ items: [{ id: 'a1', name: 'Planner', model: 'm' }, null, 'x'] }),
    ).toEqual([{ id: 'a1', name: 'Planner', model: 'm' }])
    expect(normalizeAgents(['bad'])).toEqual([])
  })
})
