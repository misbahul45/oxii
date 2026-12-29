import { describe, expect, it } from 'vitest'

import {
  accountDeactivateResultSchema,
  sessionRevokeBodySchema,
  sessionRevokeResultSchema,
} from './account-security.schema'

const SESSION_ID = '3f2d5a68-9f1e-4c7b-a2d4-8b6c1e0f9a77'

describe('sessionRevokeBodySchema', () => {
  it('accepts a session id payload', () => {
    const result = sessionRevokeBodySchema.safeParse({ session_id: SESSION_ID })
    expect(result.success).toBe(true)
  })

  it('rejects a non-uuid session id', () => {
    const result = sessionRevokeBodySchema.safeParse({ session_id: 'not-a-uuid' })
    expect(result.success).toBe(false)
  })

  it('rejects a missing session id', () => {
    const result = sessionRevokeBodySchema.safeParse({})
    expect(result.success).toBe(false)
  })

  it('rejects unknown fields', () => {
    const result = sessionRevokeBodySchema.safeParse({
      session_id: SESSION_ID,
      token: 'leak-attempt',
    })
    expect(result.success).toBe(false)
  })
})

describe('accountDeactivateResultSchema', () => {
  it('accepts a deactivated payload with retention days', () => {
    const result = accountDeactivateResultSchema.safeParse({
      status: 'deactivated',
      retention_days: 30,
    })
    expect(result.success).toBe(true)
  })

  it('rejects an unknown status', () => {
    const result = accountDeactivateResultSchema.safeParse({
      status: 'active',
      retention_days: 30,
    })
    expect(result.success).toBe(false)
  })
})

describe('sessionRevokeResultSchema', () => {
  it('accepts a revoked payload', () => {
    const result = sessionRevokeResultSchema.safeParse({
      session_id: SESSION_ID,
      revoked: true,
    })
    expect(result.success).toBe(true)
  })

  it('rejects a payload that did not revoke', () => {
    const result = sessionRevokeResultSchema.safeParse({
      session_id: SESSION_ID,
      revoked: false,
    })
    expect(result.success).toBe(false)
  })
})
