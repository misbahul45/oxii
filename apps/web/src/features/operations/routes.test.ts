import { describe, it, expect } from 'vitest'
import { isProtectedPath } from '@/lib/auth/route-guard'
import { operations, resolveEndpoint } from './routes'

describe('Business operations', () => {
  it('protects every registered D2 business flow and keeps public pages open', () => {
    expect(operations).toHaveLength(34)
    for (const row of operations) expect(isProtectedPath(row.page)).toBe(true)
    expect(isProtectedPath('/help')).toBe(false)
    expect(isProtectedPath('/')).toBe(false)
  })
  it('only resolves documented commands with valid path parameters', () => {
    const id = 'd390c6ae-e26d-4adc-8638-12cd8b85320f'
    expect(resolveEndpoint('SAL-003', id)).toBe('/api/v1/orders/' + id + '/payments')
    expect(resolveEndpoint('SAL-003', '../settings')).toBeNull()
    expect(resolveEndpoint('SAL-003')).toBeNull()
    expect(resolveEndpoint('PRD-001', id)).toBeNull()
    expect(resolveEndpoint('admin')).toBeNull()
  })
})
