import { describe, expect, it } from 'vitest'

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
})
