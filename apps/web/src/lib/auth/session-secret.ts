const PLACEHOLDER_SECRETS = new Set([
  '',
  'replace_me',
  'changeme',
  'change-me',
  'your-value-here',
  'secret',
  'development',
])

export const LOCAL_DEV_SESSION_SECRET = 'oxii-local-development-session-secret-only'

function isProductionLike(env: Partial<NodeJS.ProcessEnv>): boolean {
  const appEnv = env.APP_ENV?.toLowerCase()
  return env.NODE_ENV === 'production' || appEnv === 'production' || appEnv === 'preview'
}

export function resolveSessionSecret(env: Partial<NodeJS.ProcessEnv> = process.env): string | null {
  const configured = env.SESSION_SECRET?.trim() ?? ''
  if (!PLACEHOLDER_SECRETS.has(configured.toLowerCase())) {
    return configured
  }
  if (isProductionLike(env)) return null
  return LOCAL_DEV_SESSION_SECRET
}

export function requireSessionSecret(env: Partial<NodeJS.ProcessEnv> = process.env): string {
  const secret = resolveSessionSecret(env)
  if (!secret) {
    throw new Error('SESSION_SECRET is not configured for this environment')
  }
  return secret
}
