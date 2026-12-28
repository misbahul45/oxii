import { afterEach, describe, expect, it, vi } from 'vitest'

import { isSameOriginRequest } from './csrf'

function request(headers: Record<string, string> = {}): Request {
  return new Request('https://app.oxii.test/api/jobs', { method: 'POST', headers })
}

describe('same-origin CSRF check', () => {
  afterEach(() => vi.unstubAllEnvs())

  it('accepts a matching origin', () => {
    expect(isSameOriginRequest(request({ origin: 'https://app.oxii.test' }))).toBe(true)
  })

  it('rejects a mismatched or malformed origin', () => {
    expect(isSameOriginRequest(request({ origin: 'https://evil.test' }))).toBe(false)
    expect(isSameOriginRequest(request({ origin: 'not-a-url' }))).toBe(false)
  })

  it('uses fetch metadata and referer as fallbacks', () => {
    expect(isSameOriginRequest(request({ 'sec-fetch-site': 'same-origin' }))).toBe(true)
    expect(isSameOriginRequest(request({ 'sec-fetch-site': 'cross-site' }))).toBe(false)
    expect(isSameOriginRequest(request({ referer: 'https://app.oxii.test/jobs' }))).toBe(true)
  })

  it('rejects requests without any same-origin signal', () => {
    expect(isSameOriginRequest(request())).toBe(false)
  })

  it('compares the browser host when the server listens on a wildcard address', () => {
    vi.stubEnv('NODE_ENV', 'development')
    vi.stubEnv('APP_ENV', 'development')
    const local = (origin: string) =>
      new Request('http://0.0.0.0:3000/api/jobs', {
        method: 'POST',
        headers: { host: '127.0.0.1:3000', origin },
      })
    expect(isSameOriginRequest(local('http://127.0.0.1:3000'))).toBe(true)
    expect(isSameOriginRequest(local('http://evil.test'))).toBe(false)
    vi.stubEnv('APP_ENV', 'preview')
    expect(isSameOriginRequest(local('http://127.0.0.1:3000'))).toBe(false)
  })

  it('uses the configured public origin behind the service router', () => {
    vi.stubEnv('OXII_API_INTERNAL_URL', 'http://127.0.0.1:8200')
    vi.stubEnv('WEB_BASE_URL', 'https://oxii.example')
    const forwarded = (origin: string) =>
      new Request('http://127.0.0.1:8300/bff/jobs', { method: 'POST', headers: { origin } })

    expect(isSameOriginRequest(forwarded('https://oxii.example'))).toBe(true)
    expect(isSameOriginRequest(forwarded('http://127.0.0.1:8300'))).toBe(false)
  })

  it('rejects requests behind the service router when the public origin is missing', () => {
    vi.stubEnv('OXII_API_INTERNAL_URL', 'http://127.0.0.1:8200')
    vi.stubEnv('WEB_BASE_URL', '')

    expect(isSameOriginRequest(request({ origin: 'https://app.oxii.test' }))).toBe(false)
  })
})
