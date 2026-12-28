import { NextResponse, type NextRequest } from 'next/server'

import { isProtectedPath, safeNextPath } from '@/lib/auth/route-guard'
import { resolveSessionSecret } from '@/lib/auth/session-secret'
import { verifySessionToken } from '@/lib/auth/session-token'
import { SESSION_COOKIE_NAME } from '@/lib/config/app'

export async function proxy(request: NextRequest): Promise<NextResponse> {
  const { pathname } = request.nextUrl
  if (!isProtectedPath(pathname)) return NextResponse.next()

  const rawCookie = request.cookies.get(SESSION_COOKIE_NAME)?.value
  const secret = resolveSessionSecret()
  const session = rawCookie && secret ? await verifySessionToken(rawCookie, secret) : null
  if (session) return NextResponse.next()

  const loginUrl = request.nextUrl.clone()
  loginUrl.pathname = '/login'
  loginUrl.search = ''
  loginUrl.searchParams.set('next', safeNextPath(pathname))
  const response = NextResponse.redirect(loginUrl)
  if (rawCookie) response.cookies.delete(SESSION_COOKIE_NAME)
  return response
}

export const config = {
  matcher: [
    '/dashboard/:path*',
    '/copilot/:path*',
    '/orchestrator/:path*',
    '/jobs/:path*',
    '/settings/:path*',
  ],
}
