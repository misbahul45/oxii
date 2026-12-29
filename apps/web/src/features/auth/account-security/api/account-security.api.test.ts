import { afterEach, describe, expect, it, vi } from 'vitest'

const bffRequestMock = vi.hoisted(() => vi.fn())

vi.mock('@/lib/api/bff-client', () => ({
  bffRequest: bffRequestMock,
  BffError: class BffError extends Error {
    readonly status: number
    readonly code: string
    constructor(input: { status: number; code: string; message: string }) {
      super(input.message)
      this.status = input.status
      this.code = input.code
    }
  },
}))

import { deactivateAccount, revokeSession } from './account-security.api'

const IDEMPOTENCY_KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'
const SESSION_ID = '3f2d5a68-9f1e-4c7b-a2d4-8b6c1e0f9a77'

afterEach(() => {
  bffRequestMock.mockReset()
})

describe('deactivateAccount', () => {
  it('posts to the deactivate endpoint with the idempotency key and no body', async () => {
    bffRequestMock.mockResolvedValue({ status: 'deactivated', retention_days: 30 })

    const result = await deactivateAccount(IDEMPOTENCY_KEY)

    expect(result).toEqual({ status: 'deactivated', retention_days: 30 })
    const call = bffRequestMock.mock.calls[0] ?? []
    expect(call[0]).toBe('/bff/auth/account/deactivate')
    expect(call[1]).toEqual({
      method: 'POST',
      headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
    })
  })

  it('rejects an unrecognized response payload', async () => {
    bffRequestMock.mockResolvedValue({ status: 'unknown' })

    await expect(deactivateAccount(IDEMPOTENCY_KEY)).rejects.toMatchObject({
      code: 'INVALID_RESPONSE',
    })
  })

  it('propagates the sole owner conflict error', async () => {
    bffRequestMock.mockRejectedValue(
      Object.assign(new Error('Transfer workspace ownership before deactivating'), {
        name: 'BffError',
        status: 409,
        code: 'ACCOUNT_OWNERSHIP_CONFLICT',
      }),
    )

    await expect(deactivateAccount(IDEMPOTENCY_KEY)).rejects.toMatchObject({
      code: 'ACCOUNT_OWNERSHIP_CONFLICT',
    })
  })
})

describe('revokeSession', () => {
  it('posts the session id to the revoke endpoint with the idempotency key', async () => {
    bffRequestMock.mockResolvedValue({ session_id: SESSION_ID, revoked: true })

    const result = await revokeSession(SESSION_ID, IDEMPOTENCY_KEY)

    expect(result).toEqual({ session_id: SESSION_ID, revoked: true })
    expect(bffRequestMock).toHaveBeenCalledWith(
      '/bff/auth/sessions/revoke',
      expect.objectContaining({
        method: 'POST',
        body: { session_id: SESSION_ID },
        headers: { 'Idempotency-Key': IDEMPOTENCY_KEY },
      }),
    )
  })

  it('rejects an unrecognized response payload', async () => {
    bffRequestMock.mockResolvedValue({ session_id: SESSION_ID, revoked: false })

    await expect(revokeSession(SESSION_ID, IDEMPOTENCY_KEY)).rejects.toMatchObject({
      code: 'INVALID_RESPONSE',
    })
  })
})
