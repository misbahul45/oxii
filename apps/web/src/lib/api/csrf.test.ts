import { describe, expect, it, vi } from 'vitest'

import { isSameOriginRequest } from './csrf'

function request(headers: Record<string, string> = {}): Request {
  return new Request('https://app.oxii.test/api/jobs', { method: 'POST', headers })
}

describe('same-origin CSRF check', () => {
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
    vi.unstubAllEnvs()
  })
})
