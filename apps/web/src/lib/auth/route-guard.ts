const PROTECTED_PATHS = ['/dashboard', '/copilot', '/orchestrator', '/jobs', '/settings']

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
