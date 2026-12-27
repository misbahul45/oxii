import { describe, expect, it } from 'vitest'

import { isProtectedPath, safeNextPath } from './route-guard'

describe('route guard', () => {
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
    expect(safeNextPath(null)).toBe('/dashboard')
  })
})
