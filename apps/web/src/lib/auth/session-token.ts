import { requireSessionSecret } from './session-secret'

export type SessionPayload = {
  sub: string
  tenant_id: string
  email: string
  role: string
  token: string
  iat: number
  exp: number
}

const TOKEN_VERSION = 'oxs1'
const encoder = new TextEncoder()
const decoder = new TextDecoder()

function toBase64Url(bytes: Uint8Array): string {
  let binary = ''
  for (const byte of bytes) binary += String.fromCharCode(byte)
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '')
}

function fromBase64Url(value: string): Uint8Array<ArrayBuffer> {
  const normalized = value.replace(/-/g, '+').replace(/_/g, '/')
  const padded = normalized + '='.repeat((4 - (normalized.length % 4)) % 4)
  const binary = atob(padded)
  const bytes = new Uint8Array(binary.length)
  for (let index = 0; index < binary.length; index += 1) bytes[index] = binary.charCodeAt(index)
  return bytes
}

async function importKey(secret: string): Promise<CryptoKey> {
  return crypto.subtle.importKey(
    'raw',
    encoder.encode(secret),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign', 'verify'],
  )
}

function isSessionPayload(value: unknown): value is SessionPayload {
  if (typeof value !== 'object' || value === null) return false
  const record = value as Record<string, unknown>
  return (
    typeof record.sub === 'string' &&
    record.sub.length > 0 &&
    typeof record.tenant_id === 'string' &&
    record.tenant_id.length > 0 &&
    typeof record.email === 'string' &&
    typeof record.role === 'string' &&
    typeof record.token === 'string' &&
    record.token.length > 0 &&
    typeof record.iat === 'number' &&
    typeof record.exp === 'number'
  )
}

export async function signSessionToken(
  payload: SessionPayload,
  secret: string = requireSessionSecret(),
): Promise<string> {
  const body = toBase64Url(encoder.encode(JSON.stringify(payload)))
  const key = await importKey(secret)
  const signature = await crypto.subtle.sign(
    'HMAC',
    key,
    encoder.encode(`${TOKEN_VERSION}.${body}`),
  )
  return `${TOKEN_VERSION}.${body}.${toBase64Url(new Uint8Array(signature))}`
}

export async function verifySessionToken(
  token: string | undefined | null,
  secret: string | null = requireSessionSecret(),
  nowMs: number = Date.now(),
): Promise<SessionPayload | null> {
  if (!token || !secret) return null
  const parts = token.split('.')
  if (parts.length !== 3) return null
  const [version, body, signature] = parts
  if (version !== TOKEN_VERSION || !body || !signature) return null
  try {
    const key = await importKey(secret)
    const valid = await crypto.subtle.verify(
      'HMAC',
      key,
      fromBase64Url(signature),
      encoder.encode(`${TOKEN_VERSION}.${body}`),
    )
    if (!valid) return null
    const parsed: unknown = JSON.parse(decoder.decode(fromBase64Url(body)))
    if (!isSessionPayload(parsed)) return null
    if (parsed.exp * 1000 <= nowMs) return null
    return parsed
  } catch {
    return null
  }
}

export function createSessionPayload(input: {
  user: { id: string; tenant_id: string; email: string; role: string }
  backendToken: string
  ttlSeconds: number
  nowMs?: number
}): SessionPayload {
  const issuedAt = Math.floor((input.nowMs ?? Date.now()) / 1000)
  return {
    sub: input.user.id,
    tenant_id: input.user.tenant_id,
    email: input.user.email,
    role: input.user.role,
    token: input.backendToken,
    iat: issuedAt,
    exp: issuedAt + input.ttlSeconds,
  }
}
