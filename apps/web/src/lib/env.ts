import 'server-only'

import webPackage from '../../package.json'

import { API_REQUEST_TIMEOUT_MS } from '@/lib/config/app'
import { requireSessionSecret } from '@/lib/auth/session-secret'

const PLACEHOLDER_VALUES = new Set([
  '',
  'replace_me',
  'changeme',
  'change-me',
  'your-value-here',
  'secret',
])

export class ServerConfigError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ServerConfigError'
  }
}

export type ServerConfig = {
  apiUrl: string
  internalApiSecret: string
  sessionSecret: string
  sessionTtlSeconds: number
  timeoutMs: number
  isProductionLike: boolean
  appEnv: string
  appVersion: string
}

export function isProductionLike(env: NodeJS.ProcessEnv = process.env): boolean {
  const appEnv = env.APP_ENV?.toLowerCase()
  return env.NODE_ENV === 'production' || appEnv === 'production' || appEnv === 'preview'
}

function readApiUrl(env: NodeJS.ProcessEnv, productionLike: boolean): string {
  const serviceUrl = env.OXII_API_INTERNAL_URL?.trim()
  const key = serviceUrl || env.VERCEL === '1' ? 'OXII_API_INTERNAL_URL' : 'API_URL'
  const configured = env[key]?.trim()
  if (!configured) {
    if (productionLike || env.VERCEL === '1') throw new ServerConfigError(`${key} is required`)
    return 'http://127.0.0.1:8000'
  }
  let parsed: URL
  try {
    parsed = new URL(configured)
  } catch {
    throw new ServerConfigError(`${key} must be a valid URL`)
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    throw new ServerConfigError(`${key} must use http or https`)
  }
  if (parsed.username || parsed.password) {
    throw new ServerConfigError(`${key} must not contain credentials`)
  }
  return parsed.origin + parsed.pathname.replace(/\/+$/, '')
}

function readInternalSecret(env: NodeJS.ProcessEnv, productionLike: boolean): string {
  const configured = env.INTERNAL_API_SECRET?.trim() ?? ''
  if (PLACEHOLDER_VALUES.has(configured.toLowerCase())) {
    if (productionLike) throw new ServerConfigError('INTERNAL_API_SECRET is required')
    return ''
  }
  return configured
}

function readSessionTtl(env: NodeJS.ProcessEnv): number {
  const raw = env.SESSION_TTL_SECONDS?.trim()
  if (!raw) return 28_800
  const parsed = Number.parseInt(raw, 10)
  if (!Number.isFinite(parsed) || parsed < 60 || parsed > 604_800) return 28_800
  return parsed
}

export function getServerConfig(env: NodeJS.ProcessEnv = process.env): ServerConfig {
  const productionLike = isProductionLike(env)
  const sessionSecret = requireSessionSecret(env)
  return {
    apiUrl: readApiUrl(env, productionLike),
    internalApiSecret: readInternalSecret(env, productionLike),
    sessionSecret,
    sessionTtlSeconds: readSessionTtl(env),
    timeoutMs: env.VERCEL === '1' ? 30_000 : API_REQUEST_TIMEOUT_MS,
    isProductionLike: productionLike,
    appEnv: env.APP_ENV?.trim() || env.NODE_ENV || 'development',
    appVersion: webPackage.version,
  }
}
