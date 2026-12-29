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

export function getLandingAction(hasSession: boolean) {
  return {
    href: hasSession ? landingRoutes.workspace : landingRoutes.register,

    label: hasSession ? 'Open workspace' : 'Get started',
  }
}
