import { describe, expect, it } from 'vitest'

import { createSessionPayload, signSessionToken, verifySessionToken } from './session-token'
import { resolveSessionSecret, LOCAL_DEV_SESSION_SECRET } from './session-secret'

const SECRET = 'test-session-secret-value-0123456789'

const payload = createSessionPayload({
  user: { id: 'u1', tenant_id: 't1', email: 'demo@oxii.local', role: 'admin' },
  backendToken: 'backend-token',
  ttlSeconds: 3600,
  nowMs: 1_700_000_000_000,
})

describe('session token', () => {
  it('signs and verifies a valid session', async () => {
    const token = await signSessionToken(payload, SECRET)
    const verified = await verifySessionToken(token, SECRET, 1_700_000_500_000)
    expect(verified).toMatchObject({ sub: 'u1', tenant_id: 't1', token: 'backend-token' })
  })

  it('rejects tampered and expired tokens', async () => {
    const token = await signSessionToken(payload, SECRET)
    const tampered = `${token.slice(0, -2)}aa`
    expect(await verifySessionToken(tampered, SECRET, 1_700_000_500_000)).toBeNull()
    expect(await verifySessionToken(token, 'another-secret', 1_700_000_500_000)).toBeNull()
    expect(await verifySessionToken(token, SECRET, 1_700_000_000_000 + 3_600_001_000)).toBeNull()
  })

  it('rejects malformed and missing secrets', async () => {
    expect(await verifySessionToken('garbage', SECRET)).toBeNull()
    expect(await verifySessionToken(undefined, SECRET)).toBeNull()
    expect(await verifySessionToken('a.b.c', '')).toBeNull()
  })
})

describe('session secret resolution', () => {
  it('falls back to a local dev secret outside production', () => {
    expect(resolveSessionSecret({ NODE_ENV: 'development' })).toBe(LOCAL_DEV_SESSION_SECRET)
    expect(resolveSessionSecret({ NODE_ENV: 'production' })).toBeNull()
    expect(resolveSessionSecret({ APP_ENV: 'preview' })).toBeNull()
    expect(
      resolveSessionSecret({ NODE_ENV: 'production', SESSION_SECRET: 'replace_me' }),
    ).toBeNull()
    expect(resolveSessionSecret({ NODE_ENV: 'production', SESSION_SECRET: SECRET })).toBe(SECRET)
  })
})
