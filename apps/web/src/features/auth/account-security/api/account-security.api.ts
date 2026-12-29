import { bffRequest, BffError } from '@/lib/api/bff-client'

import type { z } from 'zod'

import {
  accountDeactivateResultSchema,
  sessionListResultSchema,
  sessionRevokeResultSchema,
  type AccountDeactivateResult,
  type SessionListResult,
  type SessionRevokeResult,
} from '../schemas/account-security.schema'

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

export async function deactivateAccount(idempotencyKey: string): Promise<AccountDeactivateResult> {
  const payload = await bffRequest<unknown>('/bff/auth/account/deactivate', {
    method: 'POST',
    headers: { 'Idempotency-Key': idempotencyKey },
  })
  return parseResult(accountDeactivateResultSchema, payload)
}

export async function revokeSession(
  sessionId: string,
  idempotencyKey: string,
): Promise<SessionRevokeResult> {
  const payload = await bffRequest<unknown>('/bff/auth/sessions/revoke', {
    method: 'POST',
    body: { session_id: sessionId },
    headers: { 'Idempotency-Key': idempotencyKey },
  })
  return parseResult(sessionRevokeResultSchema, payload)
}

export async function listSessions(): Promise<SessionListResult> {
  const payload = await bffRequest<unknown>('/bff/auth/sessions', {
    redirectOnUnauthorized: true,
  })
  return parseResult(sessionListResultSchema, payload)
}
