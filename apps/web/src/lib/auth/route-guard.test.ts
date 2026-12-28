import { afterEach, describe, expect, it, vi } from 'vitest'

import { isProtectedPath, requireAuth, safeNextPath } from './route-guard'

describe('route guard', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('rejects a session when the server does not authenticate it', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 401 })))
    await expect(requireAuth()).rejects.toThrow('Authentication required')
  })

  it('accepts a session authenticated by the server', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 200 })))
    await expect(requireAuth()).resolves.toBeUndefined()
  })

  it('identifies protected routes', () => {
    expect(isProtectedPath('/dashboard')).toBe(true)
    expect(isProtectedPath('/jobs/abc')).toBe(true)
    expect(isProtectedPath('/settings')).toBe(true)
    expect(isProtectedPath('/jobsaway')).toBe(false)
    expect(isProtectedPath('/login')).toBe(false)
    expect(isProtectedPath('/')).toBe(false)
  })

  it('only allows internal next paths', () => {
    expect(safeNextPath('/jobs/123')).toBe('/jobs/123')
    expect(safeNextPath('https://evil.example')).toBe('/dashboard')
    expect(safeNextPath('//evil.example')).toBe('/dashboard')
    expect(safeNextPath('/api/jobs')).toBe('/dashboard')
    expect(safeNextPath('/bff/auth/session')).toBe('/dashboard')
    expect(safeNextPath(null)).toBe('/dashboard')
  })
})
