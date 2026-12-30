import { z } from 'zod'

import {
  consentEnforcementSchema,
  consentLookupSchema,
  consentMutationSchema,
  consentOverviewSchema,
  type ConsentEnforcement,
  type ConsentLookup,
  type ConsentMutation,
  type ConsentOverview,
  type GrantConsentBody,
  type RevokeAiConsentBody,
  type RevokeConsentBody,
} from '../schemas/settings-security.schema'

export class ConsentApiError extends Error {
  readonly status: number
  readonly code: string
  readonly requestId: string | null

  constructor(input: { status: number; code: string; message: string; requestId: string | null }) {
    super(input.message)
    this.name = 'ConsentApiError'
    this.status = input.status
    this.code = input.code
    this.requestId = input.requestId
  }
}

const errorEnvelopeSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
  }),
  request_id: z.string().optional(),
})

async function requestEnvelope<T>(
  url: string,
  schema: z.ZodType<T>,
  init?: RequestInit,
): Promise<{ data: T; requestId: string | null }> {
  const response = await fetch(url, {
    ...init,
    cache: 'no-store',
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...(init?.headers ?? {}),
    },
  })
  const raw: unknown = await response.json().catch(() => null)
  const headerRequestId = response.headers.get('x-request-id')
  if (!response.ok) {
    const parsedError = errorEnvelopeSchema.safeParse(raw)
    if (parsedError.success) {
      throw new ConsentApiError({
        status: response.status,
        code: parsedError.data.error.code,
        message: parsedError.data.error.message,
        requestId: parsedError.data.request_id ?? headerRequestId,
      })
    }
    throw new ConsentApiError({
      status: response.status,
      code: 'REQUEST_FAILED',
      message: 'Unable to complete the privacy request',
      requestId: headerRequestId,
    })
  }
  const envelope = z
    .object({
      data: schema,
      request_id: z.string().optional(),
    })
    .safeParse(raw)
  if (!envelope.success) {
    throw new ConsentApiError({
      status: 502,
      code: 'INVALID_RESPONSE',
      message: 'Received an unexpected response format from the server',
      requestId: headerRequestId,
    })
  }
  return {
    data: envelope.data.data,
    requestId: envelope.data.request_id ?? headerRequestId,
  }
}

export async function fetchConsentOverview(
  limit = 50,
  signal?: AbortSignal,
): Promise<ConsentOverview> {
  const result = await requestEnvelope(
    `/bff/settings-security/consents?limit=${limit}`,
    consentOverviewSchema,
    { signal },
  )
  return result.data
}

export async function revokeOptionalConsent(input: {
  body: RevokeConsentBody
  idempotencyKey: string
  requestId?: string
}): Promise<{ data: ConsentMutation; requestId: string | null }> {
  const headers: Record<string, string> = {
    'Idempotency-Key': input.idempotencyKey,
  }
  if (input.requestId) headers['x-request-id'] = input.requestId
  return requestEnvelope('/bff/settings-security/requests', consentMutationSchema, {
    method: 'POST',
    body: JSON.stringify(input.body),
    headers,
  })
}

export async function revokeAiConsent(input: {
  body: RevokeAiConsentBody
  idempotencyKey: string
  requestId?: string
}): Promise<{ data: ConsentMutation; requestId: string | null }> {
  const headers: Record<string, string> = {
    'Idempotency-Key': input.idempotencyKey,
  }
  if (input.requestId) headers['x-request-id'] = input.requestId
  return requestEnvelope('/bff/settings/consent/revoke', consentMutationSchema, {
    method: 'POST',
    body: JSON.stringify(input.body),
    headers,
  })
}

export async function grantOptionalConsent(input: {
  purpose: string
  body: GrantConsentBody
  idempotencyKey: string
  requestId?: string
}): Promise<{ data: ConsentMutation; requestId: string | null }> {
  const headers: Record<string, string> = {
    'Idempotency-Key': input.idempotencyKey,
  }
  if (input.requestId) headers['x-request-id'] = input.requestId
  return requestEnvelope(
    `/bff/settings-security/consents/${encodeURIComponent(input.purpose)}/grant`,
    consentMutationSchema,
    {
      method: 'POST',
      body: JSON.stringify(input.body),
      headers,
    },
  )
}

export async function fetchConsentEnforcement(
  purpose: string,
  signal?: AbortSignal,
): Promise<ConsentEnforcement> {
  const result = await requestEnvelope(
    `/bff/settings-security/consents/${encodeURIComponent(purpose)}/enforcement`,
    consentEnforcementSchema,
    { signal },
  )
  return result.data
}

export async function lookupConsentRequest(
  requestId: string,
  signal?: AbortSignal,
): Promise<ConsentLookup> {
  const result = await requestEnvelope(
    `/bff/settings-security/requests/${encodeURIComponent(requestId)}`,
    consentLookupSchema,
    { signal },
  )
  return result.data
}
