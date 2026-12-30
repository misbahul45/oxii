import { NextRequest } from 'next/server'
import { describe, expect, it } from 'vitest'

import { config, proxy } from './proxy'
import { PROTECTED_PATHS } from '@/lib/auth/route-guard'
import { SESSION_COOKIE_NAME } from '@/lib/config/app'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'

const USER_ID = '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c'
const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'

async function sessionCookie(): Promise<string> {
  const token = await signSessionToken(
    createSessionPayload({
      user: { id: USER_ID, tenant_id: TENANT_ID, email: 'demo@oxii.local', role: 'owner' },
      backendToken: 'backend-session-token-abcdef0123456789',
      ttlSeconds: 3600,
    }),
  )
  return `${SESSION_COOKIE_NAME}=${token}`
}

function request(path: string, cookie?: string): NextRequest {
  return new NextRequest(`http://localhost:3000${path}`, {
    headers: cookie ? { cookie } : undefined,
  })
}

describe('proxy', () => {
  it('protects every configured route root', () => {
    for (const path of PROTECTED_PATHS) {
      expect(config.matcher.some((entry) => entry.startsWith(`${path}/`))).toBe(true)
    }
  })

  it('sends a visitor without a session to the login route', async () => {
    const response = await proxy(request('/account/security'))

    expect(response.status).toBe(307)
    expect(response.headers.get('location')).toBe(
      'http://localhost:3000/login?next=%2Faccount%2Fsecurity',
    )
  })

  it('redirects unauthenticated workspace routes to login', async () => {
    const workspaceResponse = await proxy(request('/workspace'))
    expect(workspaceResponse.status).toBe(307)
    expect(workspaceResponse.headers.get('location')).toBe(
      'http://localhost:3000/login?next=%2Fworkspace',
    )

    const switchResponse = await proxy(request('/workspaces/switch'))
    expect(switchResponse.status).toBe(307)
    expect(switchResponse.headers.get('location')).toBe(
      'http://localhost:3000/login?next=%2Fworkspaces%2Fswitch',
    )
  })

  it('redirects unauthenticated team routes to login', async () => {
    const teamResponse = await proxy(request('/team'))
    expect(teamResponse.status).toBe(307)
    expect(teamResponse.headers.get('location')).toBe('http://localhost:3000/login?next=%2Fteam')

    const removeResponse = await proxy(request('/team/members/remove'))
    expect(removeResponse.status).toBe(307)
    expect(removeResponse.headers.get('location')).toBe(
      'http://localhost:3000/login?next=%2Fteam%2Fmembers%2Fremove',
    )
  })

  it('drops a session cookie that fails verification', async () => {
    const response = await proxy(request('/account/security', `${SESSION_COOKIE_NAME}=tampered`))

    expect(response.status).toBe(307)
    expect(response.headers.get('location')).toBe(
      'http://localhost:3000/login?next=%2Faccount%2Fsecurity',
    )
    expect(response.headers.get('set-cookie')).toContain(`${SESSION_COOKIE_NAME}=`)
  })

  it('allows a verified session through to the protected route', async () => {
    const response = await proxy(request('/account/security', await sessionCookie()))

    expect(response.status).toBe(200)
    expect(response.headers.get('x-middleware-next')).toBe('1')
    expect(response.headers.get('set-cookie')).toBeNull()
  })

  it('leaves public routes alone', async () => {
    const response = await proxy(request('/'))

    expect(response.headers.get('x-middleware-next')).toBe('1')
  })
})
