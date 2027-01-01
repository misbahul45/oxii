export const PROTECTED_PATHS = [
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
] as const

export type RouteDecision =
  { action: 'allow' } | { action: 'notFound' } | { action: 'redirect'; destination: string }

export async function requireAuth(): Promise<void> {
  const response = await fetch('/bff/auth/session', {
    credentials: 'same-origin',
    cache: 'no-store',
  })
  if (!response.ok) throw new Error('Authentication required')
}

export function isProtectedPath(pathname: string): boolean {
  return PROTECTED_PATHS.some((path) => pathname === path || pathname.startsWith(`${path}/`))
}

export function safeNextPath(next?: string | null): string {
  const destination = next?.trim()
  if (!destination || !destination.startsWith('/') || destination.startsWith('//')) {
    return '/dashboard'
  }
  if (/^\/(?:api|bff)(?:[/?#]|$)/.test(destination)) return '/dashboard'
  return destination
}

export function loginRedirectPath(pathname: string): string {
  return `/login?next=${encodeURIComponent(safeNextPath(pathname))}`
}

export function resolveRouteGuard(input: {
  pathname: string
  hasSession: boolean
  role?: string
}): RouteDecision {
  if (!isProtectedPath(input.pathname)) return { action: 'allow' }
  if (input.hasSession) {
    const admin = /^\/(admin|administration)(\/|$)/.test(input.pathname)
    if (/^\/admin\/plans(\/|$)/.test(input.pathname) && input.role !== 'ADMIN')
      return { action: 'notFound' }
    if (admin && input.role !== 'ADMIN') return { action: 'redirect', destination: '/dashboard' }
    if (!admin && input.role === 'ADMIN') return { action: 'redirect', destination: '/admin/plans' }
    return { action: 'allow' }
  }
  return { action: 'redirect', destination: loginRedirectPath(input.pathname) }
}
