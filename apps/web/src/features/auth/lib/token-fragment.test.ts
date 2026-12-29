import { describe, expect, it } from 'vitest'

import { parseTokenFragment, withoutFragment } from './token-fragment'

const TOKEN = 'v1.9f8c1b7e5d3a4c2b8a6f0e1d2c3b4a59'

describe('token fragments', () => {
  it('reads a token from the url fragment', () => {
    expect(parseTokenFragment(`#token=${TOKEN}`)).toEqual({ kind: 'token', token: TOKEN })
  })

  it('decodes percent-encoded tokens', () => {
    expect(parseTokenFragment('#token=a%2Bb%2Fc%3D1234567890123456')).toEqual({
      kind: 'token',
      token: 'a+b/c=1234567890123456',
    })
  })

  it('reports a missing token without inventing one', () => {
    expect(parseTokenFragment('')).toEqual({ kind: 'missing' })
    expect(parseTokenFragment('#')).toEqual({ kind: 'missing' })
    expect(parseTokenFragment('#state=abc')).toEqual({ kind: 'missing' })
    expect(parseTokenFragment('#token=')).toEqual({ kind: 'missing' })
  })

  it('rejects tokens that cannot be real', () => {
    expect(parseTokenFragment('#token=short')).toEqual({ kind: 'invalid' })
    expect(parseTokenFragment(`#token=${'a'.repeat(513)}`)).toEqual({ kind: 'invalid' })
    expect(parseTokenFragment('#token=has%20space%20inside%20the%20token')).toEqual({
      kind: 'invalid',
    })
  })

  it('strips a fragment without touching the rest of the url', () => {
    expect(withoutFragment(`https://app.oxii.test/auth/email/verify#token=${TOKEN}`)).toBe(
      'https://app.oxii.test/auth/email/verify',
    )
    expect(withoutFragment('/auth/email/verify?next=%2Fdashboard#token=abc')).toBe(
      '/auth/email/verify?next=%2Fdashboard',
    )
    expect(withoutFragment('/auth/email/verify')).toBe('/auth/email/verify')
  })
})
