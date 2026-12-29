import { AUTH_TOKEN_MAX_CHARS, AUTH_TOKEN_MIN_CHARS } from '@/lib/config/app'

export type TokenFragment =
  { kind: 'token'; token: string } | { kind: 'missing' } | { kind: 'invalid' }

export function parseTokenFragment(hash: string): TokenFragment {
  if (!hash) return { kind: 'missing' }
  const withoutHash = hash.startsWith('#') ? hash.slice(1) : hash
  if (!withoutHash) return { kind: 'missing' }

  const raw = new URLSearchParams(withoutHash).get('token')
  if (raw === null) return { kind: 'missing' }

  const token = raw.trim()
  if (!token) return { kind: 'missing' }
  if (token.length < AUTH_TOKEN_MIN_CHARS || token.length > AUTH_TOKEN_MAX_CHARS) {
    return { kind: 'invalid' }
  }
  if (/\s/.test(token)) return { kind: 'invalid' }

  return { kind: 'token', token }
}

export function withoutFragment(url: string): string {
  const index = url.indexOf('#')
  return index === -1 ? url : url.slice(0, index)
}
