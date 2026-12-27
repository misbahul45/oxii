const PROTECTED_PATHS = ['/dashboard', '/copilot', '/orchestrator', '/jobs', '/settings']

export function isProtectedPath(pathname: string): boolean {
  return PROTECTED_PATHS.some((path) => pathname === path || pathname.startsWith(`${path}/`))
}

export function safeNextPath(next?: string | null): string {
  const destination = next?.trim()
  if (!destination || !destination.startsWith('/') || destination.startsWith('//')) {
    return '/dashboard'
  }
  if (destination.startsWith('/api/')) return '/dashboard'
  return destination
}
