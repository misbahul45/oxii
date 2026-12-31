export const landingLinks = [
  {
    label: 'Product',
    href: '#product',
  },
  {
    label: 'Solutions',
    href: '#capabilities',
  },
  {
    label: 'Workflow',
    href: '#workflow',
  },
  {
    label: 'AI control',
    href: '#control',
  },
  {
    label: 'Customers',
    href: '#customers',
  },
] as const

export const landingRoutes = {
  login: '/login',
  register: '/authentication',
  workspace: '/dashboard',
  settings: '/settings',
} as const

export type LandingAction = {
  href: typeof landingRoutes.workspace | typeof landingRoutes.register
  label: string
  shortLabel: string
} | null

export function getLandingAction(hasSession: boolean, enabled = 'true'): LandingAction {
  if (hasSession) {
    return { href: landingRoutes.workspace, label: 'Open workspace', shortLabel: 'Workspace' }
  }
  if (enabled !== 'true') {
    const reason = enabled === 'false' ? 'disabled' : 'invalid'
    console.warn(`OXII_LANDING_REGISTRATION_ENABLED: ${reason}`)
    return null
  }
  return { href: landingRoutes.register, label: 'Get started', shortLabel: 'Get started' }
}
