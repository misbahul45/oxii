import { z } from 'zod'

import { bffRequest, BffError } from '@/lib/api/bff-client'
import type { PublicUser } from '@/lib/types/api'

export type LoginInput = {
  email: string
  password: string
}

export type RegistrationInput = {
  email: string
  password: string
}

export type RegistrationStatus = 'registration_accepted' | 'pending_verification'

const registrationResultSchema = z.object({
  status: z.enum(['registration_accepted', 'pending_verification']),
})
const passwordResetRequestResultSchema = z.object({ status: z.literal('reset_requested') })
const emailVerificationResultSchema = z.object({ status: z.literal('active') })
const passwordResetConfirmResultSchema = z.object({ status: z.literal('password_reset') })

function parseResult<T>(schema: z.ZodType<T>, payload: unknown): T {
  const parsed = schema.safeParse(payload)
  if (!parsed.success) {
    throw new BffError({
      status: 502,
      code: 'INVALID_RESPONSE',
      message: 'Respons server tidak dikenali. Coba lagi sebentar.',
    })
  }
  return parsed.data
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

export async function requestRegistration(
  input: RegistrationInput,
  idempotencyKey: string,
): Promise<RegistrationStatus> {
  const payload = await bffRequest<unknown>('/bff/auth/register', {
    method: 'POST',
    body: input,
    headers: { 'Idempotency-Key': idempotencyKey },
  })
  return parseResult(registrationResultSchema, payload).status
}

export async function requestEmailVerification(
  token: string,
  idempotencyKey: string,
): Promise<'active'> {
  const payload = await bffRequest<unknown>('/bff/auth/email/verify', {
    method: 'POST',
    body: { token },
    headers: { 'Idempotency-Key': idempotencyKey },
  })
  return parseResult(emailVerificationResultSchema, payload).status
}

export async function requestPasswordReset(
  email: string,
  idempotencyKey: string,
): Promise<'reset_requested'> {
  const payload = await bffRequest<unknown>('/bff/auth/password/reset', {
    method: 'POST',
    body: { email },
    headers: { 'Idempotency-Key': idempotencyKey },
  })
  return parseResult(passwordResetRequestResultSchema, payload).status
}

export async function confirmPasswordReset(
  input: { token: string; password: string },
  idempotencyKey: string,
): Promise<'password_reset'> {
  const payload = await bffRequest<unknown>('/bff/auth/password/reset/confirm', {
    method: 'POST',
    body: input,
    headers: { 'Idempotency-Key': idempotencyKey },
  })
  return parseResult(passwordResetConfirmResultSchema, payload).status
}
