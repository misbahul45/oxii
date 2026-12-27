'use server'

import { redirect } from 'next/navigation'
import { getSession } from './session'

export function safeNextPath(next?: string | undefined): string {
  const dest = next?.trim() || '/login'
  if (dest === '/login') return dest
  if (!dest.startsWith('/')) return '/login'
  return dest
}

export async function requireAuth(): Promise<{ user: PublicUser; session: Awaited<ReturnType<typeof getSession>> }> {
  const session = await getSession()
  if (!session) {
    redirect('/login')
  }
  const user: PublicUser = session.user
  if (!user) {
    redirect('/login')
  }
  return { user, session }
}

export async function optionalAuth() {
  const session = await getSession()
  return { session, user: session?.user || null }
}

export type { PublicUser } from '@/lib/types/api'