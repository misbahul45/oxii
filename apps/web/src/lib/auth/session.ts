import 'server-only'

import { cookies } from 'next/headers'

import { SESSION_COOKIE_NAME } from '@/lib/config/app'
import { getServerConfig } from '@/lib/env'
import { resolveSessionSecret } from './session-secret'
import { verifySessionToken, type SessionPayload } from './session-token'
import { useSession as tanstackUseSession } from '@tanstack/react-query'

export async function getSession(): Promise<SessionPayload | null> {
  const store = await cookies()
  const raw = store.get(SESSION_COOKIE_NAME)?.value
  if (!raw) return null
  const secret = resolveSessionSecret()
  if (!secret) return null
  return verifySessionToken(raw, secret)
}

export async function setSessionCookie(token: string, maxAgeSeconds: number): Promise<void> {
  const config = getServerConfig()
  const store = await cookies()
  store.set(SESSION_COOKIE_NAME, token, {
    httpOnly: true,
    sameSite: 'lax',
    secure: config.isProductionLike,
    path: '/',
    maxAge: maxAgeSeconds,
  })
}

export async function clearSessionCookie(): Promise<void> {
  const store = await cookies()
  store.set(SESSION_COOKIE_NAME, '', {
    httpOnly: true,
    sameSite: 'lax',
    secure: process.env.NODE_ENV === 'production',
    path: '/',
    maxAge: 0,
  })
}

export function useSession() {
  return tanstackUseSession()
}
