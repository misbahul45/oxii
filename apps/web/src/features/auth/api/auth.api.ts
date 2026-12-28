import { bffRequest } from '@/lib/api/bff-client'
import type { PublicUser } from '@/lib/types/api'

export type LoginInput = {
  email: string
  password: string
}

export async function loginWithPassword(input: LoginInput): Promise<PublicUser> {
  const data = await bffRequest<{ user: PublicUser }>('/bff/auth/login', {
    method: 'POST',
    body: input,
  })
  return data.user
}

export async function logoutSession(): Promise<void> {
  await bffRequest<{ logged_out: boolean }>('/bff/auth/logout', { method: 'POST' })
}

export async function fetchSessionUser(): Promise<PublicUser> {
  const data = await bffRequest<{ user: PublicUser }>('/bff/auth/session')
  return data.user
}
