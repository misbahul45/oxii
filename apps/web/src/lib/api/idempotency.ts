const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i

export function isIdempotencyKey(value: string): boolean {
  return UUID_PATTERN.test(value.trim())
}

export function readIdempotencyKey(headers: Headers): string | null {
  const raw = headers.get('idempotency-key')?.trim()
  if (!raw || !isIdempotencyKey(raw)) return null
  return raw
}

export type IdempotencyKeyStore = {
  keyFor(payload: string): string
  clear(): void
}

export function createIdempotencyKeyStore(): IdempotencyKeyStore {
  const keys = new Map<string, string>()

  return {
    keyFor(payload) {
      const existing = keys.get(payload)
      if (existing) return existing
      const key = crypto.randomUUID()
      keys.set(payload, key)
      return key
    },
    clear() {
      keys.clear()
    },
  }
}
