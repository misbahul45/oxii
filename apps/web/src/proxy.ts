import { NextResponse, type NextRequest } from 'next/server'

import { resolveRouteGuard } from '@/lib/auth/route-guard'
import { resolveSessionSecret } from '@/lib/auth/session-secret'
import { verifySessionToken } from '@/lib/auth/session-token'
import { SESSION_COOKIE_NAME } from '@/lib/config/app'

export async function proxy(request: NextRequest): Promise<NextResponse> {
  const { pathname } = request.nextUrl
  const rawCookie = request.cookies.get(SESSION_COOKIE_NAME)?.value
  const secret = resolveSessionSecret()
  const session = rawCookie && secret ? await verifySessionToken(rawCookie, secret) : null
  const decision = resolveRouteGuard({
    pathname,
    hasSession: session !== null,
    role: session?.role,
  })

  if (decision.action === 'notFound')
    return new NextResponse(null, {
      status: 404,
      headers: { 'Cache-Control': 'private, no-store' },
    })
  if (decision.action === 'allow') return NextResponse.next()

  const response = NextResponse.redirect(new URL(decision.destination, request.nextUrl.origin))
  if (rawCookie && !session) response.cookies.delete(SESSION_COOKIE_NAME)
  return response
}

export const config = {
  matcher: [
    '/business/:path*',
    '/admin/:path*',
    '/multimodal/:path*',
    '/documents/:path*',
    '/integrations/:path*',
    '/import-sync/:path*',
    '/imports/:path*',
    '/support/:path*',
    '/administration/:path*',
    '/payments/:path*',
    '/analytics/:path*',
    '/campaigns/:path*',
    '/catalog/:path*',
    '/command-center/:path*',
    '/customers/:path*',
    '/digital-twin/:path*',
    '/finance/:path*',
    '/inbox/:path*',
    '/inventory/:path*',
    '/market/:path*',
    '/market-intelligence/:path*',
    '/marketing/:path*',
    '/orders/:path*',
    '/outcome/:path*',
    '/outcomes/:path*',
    '/procurement/:path*',
    '/products/:path*',
    '/purchase-orders/:path*',
    '/sales/:path*',
    '/sandbox/:path*',
    '/stock-reconciliations/:path*',
    '/stock-reservations/:path*',
    '/stock-transfers/:path*',
    '/strategy/:path*',
    '/account/:path*',
    '/billing/:path*',
    '/copilot/:path*',
    '/dashboard/:path*',
    '/decisions/:path*',
    '/jobs/:path*',
    '/knowledge/:path*',
    '/notifications/:path*',
    '/onboarding/:path*',
    '/orchestrator/:path*',
    '/policy/:path*',
    '/settings/:path*',
    '/team/:path*',
    '/workspace/:path*',
    '/workspaces/:path*',
  ],
}
