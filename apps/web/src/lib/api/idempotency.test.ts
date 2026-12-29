import { describe, expect, it } from 'vitest'

import { createIdempotencyKeyStore, isIdempotencyKey, readIdempotencyKey } from './idempotency'

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/

describe('idempotency keys', () => {
  it('reuses the key while the payload is unchanged', () => {
    const store = createIdempotencyKeyStore()
    const first = store.keyFor('pendaftaran:demo@oxii.local')

    expect(store.keyFor('pendaftaran:demo@oxii.local')).toBe(first)
    expect(first).toMatch(UUID_PATTERN)
  })

  it('issues a new key when the payload changes', () => {
    const store = createIdempotencyKeyStore()
    const first = store.keyFor('pendaftaran:demo@oxii.local:sandi-lama-123')
    const second = store.keyFor('pendaftaran:demo@oxii.local:sandi-baru-123')

    expect(second).not.toBe(first)
    expect(store.keyFor('pendaftaran:demo@oxii.local:sandi-baru-123')).toBe(second)
  })

  it('forgets keys after a successful attempt so the next attempt is new', () => {
    const store = createIdempotencyKeyStore()
    const first = store.keyFor('reset:demo@oxii.local')

    store.clear()

    expect(store.keyFor('reset:demo@oxii.local')).not.toBe(first)
  })

  it('accepts only UUID values from the request header', () => {
    const key = crypto.randomUUID()

    expect(isIdempotencyKey(key)).toBe(true)
    expect(isIdempotencyKey(key.toUpperCase())).toBe(true)
    expect(isIdempotencyKey('not-a-uuid')).toBe(false)
    expect(isIdempotencyKey('')).toBe(false)
    expect(readIdempotencyKey(new Headers({ 'idempotency-key': key }))).toBe(key)
    expect(readIdempotencyKey(new Headers({ 'idempotency-key': 'short' }))).toBeNull()
    expect(readIdempotencyKey(new Headers())).toBeNull()
  })
})
