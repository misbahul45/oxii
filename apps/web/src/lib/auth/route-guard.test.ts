import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  PROTECTED_PATHS,
  isProtectedPath,
  loginRedirectPath,
  requireAuth,
  resolveRouteGuard,
  safeNextPath,
} from './route-guard'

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
    for (const path of ['/notifications', '/onboarding', '/policy', '/decisions']) {
      expect(resolveRouteGuard({ pathname: path, hasSession: false })).toEqual({
        action: 'redirect',
        destination: loginRedirectPath(path),
      })
    }
    expect(isProtectedPath('/billing')).toBe(true)
    expect(isProtectedPath('/billing/usage')).toBe(true)
    expect(isProtectedPath('/dashboard')).toBe(true)
    expect(isProtectedPath('/jobs/abc')).toBe(true)
    expect(isProtectedPath('/knowledge')).toBe(true)
    expect(isProtectedPath('/knowledge/documents/123/archive')).toBe(true)
    expect(isProtectedPath('/settings')).toBe(true)
    expect(isProtectedPath('/team')).toBe(true)
    expect(isProtectedPath('/team/invitations')).toBe(true)
    expect(isProtectedPath('/team/members/remove')).toBe(true)
    expect(isProtectedPath('/account')).toBe(true)
    expect(isProtectedPath('/account/security')).toBe(true)
    expect(isProtectedPath('/workspace')).toBe(true)
    expect(isProtectedPath('/workspaces')).toBe(true)
    expect(isProtectedPath('/workspaces/switch')).toBe(true)
    expect(isProtectedPath('/jobsaway')).toBe(false)
    expect(isProtectedPath('/login')).toBe(false)
    expect(isProtectedPath('/')).toBe(false)
  })

  it('separates the platform shell from the customer workspace', () => {
    expect(
      resolveRouteGuard({ pathname: '/admin/accounts', hasSession: true, role: 'USER' }),
    ).toEqual({ action: 'redirect', destination: '/dashboard' })
    expect(
      resolveRouteGuard({ pathname: '/admin/plans', hasSession: true, role: 'USER' }),
    ).toEqual({ action: 'notFound' })
    expect(
      resolveRouteGuard({ pathname: '/admin/plans', hasSession: true, role: 'ADMIN' }),
    ).toEqual({ action: 'allow' })
    expect(
      resolveRouteGuard({ pathname: '/administration', hasSession: true, role: 'ADMIN' }),
    ).toEqual({ action: 'allow' })
    expect(resolveRouteGuard({ pathname: '/multimodal', hasSession: true, role: 'ADMIN' })).toEqual(
      { action: 'redirect', destination: '/admin/plans' },
    )
  })

  it('only allows internal next paths', () => {
    expect(safeNextPath('/jobs/123')).toBe('/jobs/123')
    expect(safeNextPath('https://evil.example')).toBe('/dashboard')
    expect(safeNextPath('//evil.example')).toBe('/dashboard')
    expect(safeNextPath('/api/jobs')).toBe('/dashboard')
    expect(safeNextPath('/bff/auth/session')).toBe('/dashboard')
    expect(safeNextPath(null)).toBe('/dashboard')
  })

  it('builds a login redirect that keeps the original destination', () => {
    expect(loginRedirectPath('/account/security')).toBe('/login?next=%2Faccount%2Fsecurity')
    expect(loginRedirectPath('/api/jobs')).toBe('/login?next=%2Fdashboard')
  })

  it('redirects an unauthenticated visitor away from a protected route', () => {
    expect(resolveRouteGuard({ pathname: '/account/security', hasSession: false })).toEqual({
      action: 'redirect',
      destination: '/login?next=%2Faccount%2Fsecurity',
    })
    expect(resolveRouteGuard({ pathname: '/dashboard', hasSession: false })).toEqual({
      action: 'redirect',
      destination: '/login?next=%2Fdashboard',
    })
    expect(resolveRouteGuard({ pathname: '/workspace', hasSession: false })).toEqual({
      action: 'redirect',
      destination: '/login?next=%2Fworkspace',
    })
    expect(resolveRouteGuard({ pathname: '/workspaces/switch', hasSession: false })).toEqual({
      action: 'redirect',
      destination: '/login?next=%2Fworkspaces%2Fswitch',
    })
    expect(resolveRouteGuard({ pathname: '/team', hasSession: false })).toEqual({
      action: 'redirect',
      destination: '/login?next=%2Fteam',
    })
  })

  it('allows a protected route once the session is selected', () => {
    expect(resolveRouteGuard({ pathname: '/account/security', hasSession: true })).toEqual({
      action: 'allow',
    })
  })

  it('allows public routes with or without a session', () => {
    expect(resolveRouteGuard({ pathname: '/', hasSession: false })).toEqual({ action: 'allow' })
    expect(resolveRouteGuard({ pathname: '/login', hasSession: false })).toEqual({
      action: 'allow',
    })
    expect(resolveRouteGuard({ pathname: '/login', hasSession: true })).toEqual({ action: 'allow' })
  })

  it('exposes every protected root for the proxy matcher', () => {
    expect([...PROTECTED_PATHS].sort()).toEqual(
      [
        '/business',
        '/admin',
        '/multimodal',
        '/documents',
        '/integrations',
        '/import-sync',
        '/imports',
        '/support',
        '/administration',
        '/payments',
        '/account',
        '/billing',
        '/copilot',
        '/dashboard',
        '/decisions',
        '/jobs',
        '/knowledge',
        '/notifications',
        '/onboarding',
        '/orchestrator',
        '/policy',
        '/settings',
        '/team',
        '/workspace',
        '/workspaces',
        '/analytics',
        '/campaigns',
        '/catalog',
        '/command-center',
        '/customers',
        '/digital-twin',
        '/finance',
        '/inbox',
        '/inventory',
        '/market',
        '/market-intelligence',
        '/marketing',
        '/orders',
        '/outcome',
        '/outcomes',
        '/procurement',
        '/products',
        '/purchase-orders',
        '/sales',
        '/sandbox',
        '/stock-reconciliations',
        '/stock-reservations',
        '/stock-transfers',
        '/strategy',
      ].sort(),
    )
  })
})
