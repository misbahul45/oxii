import {
  policyLookupDataSchema,
  policyMutationDataSchema,
  policyOverviewSchema,
  type ActivatePolicyRevisionInput,
  type CreatePolicyInput,
  type PolicyLookupResult,
  type PolicyMutationResult,
  type PolicyOverview,
} from '../schemas/policy.schema'

export class PolicyApiError extends Error {
  readonly status: number
  readonly code: string
  readonly requestId: string | null

  constructor(input: { status: number; code: string; message: string; requestId?: string | null }) {
    super(input.message)
    this.name = 'PolicyApiError'
    this.status = input.status
    this.code = input.code
    this.requestId = input.requestId ?? null
  }
}

async function parseEnvelope<T>(
  response: Response,
  parser: (value: unknown) => T,
): Promise<{ data: T; requestId: string | null }> {
  const payload = (await response.json().catch(() => null)) as Record<string, unknown> | null
  const requestId =
    (typeof payload?.request_id === 'string' ? payload.request_id : null) ??
    response.headers.get('x-request-id')

  if (!response.ok) {
    const errorObj =
      payload && typeof payload.error === 'object' && payload.error !== null
        ? (payload.error as Record<string, unknown>)
        : null
    const code = typeof errorObj?.code === 'string' ? errorObj.code : 'REQUEST_FAILED'
    const message =
      typeof errorObj?.message === 'string' ? errorObj.message : 'Permintaan kebijakan gagal'
    throw new PolicyApiError({ status: response.status, code, message, requestId })
  }

  return { data: parser(payload?.data), requestId }
}

export async function fetchPolicyOverview(params: {
  policyKey?: string
  limit?: number
  offset?: number
}): Promise<PolicyOverview> {
  const search = new URLSearchParams({
    policy_key: params.policyKey ?? 'spending_approval_limit',
    limit: String(params.limit ?? 20),
    offset: String(params.offset ?? 0),
  })
  const response = await fetch(`/bff/automation-policy?${search.toString()}`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => policyOverviewSchema.parse(raw))
  return parsed.data
}

export async function createPolicyRequest(
  input: CreatePolicyInput,
  idempotencyKey: string,
): Promise<PolicyMutationResult> {
  const response = await fetch('/bff/automation-policy/requests', {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      'Idempotency-Key': idempotencyKey,
    },
    body: JSON.stringify(input),
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => policyMutationDataSchema.parse(raw))
  return parsed.data
}

export async function activatePolicyRevision(
  policyId: string,
  input: ActivatePolicyRevisionInput,
  idempotencyKey: string,
): Promise<PolicyMutationResult> {
  const response = await fetch(
    `/bff/automation/policies/${encodeURIComponent(policyId)}/activate`,
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
        'Idempotency-Key': idempotencyKey,
      },
      body: JSON.stringify(input),
      cache: 'no-store',
    },
  )
  const parsed = await parseEnvelope(response, (raw) => policyMutationDataSchema.parse(raw))
  return parsed.data
}

export async function lookupPolicyRequest(requestId: string): Promise<PolicyLookupResult> {
  const response = await fetch(`/bff/automation-policy/requests/${encodeURIComponent(requestId)}`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => policyLookupDataSchema.parse(raw))
  return parsed.data
}
