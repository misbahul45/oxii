import {
  approvalListDataSchema,
  approvalLookupDataSchema,
  approvalMutationDataSchema,
  type ApprovalListData,
  type ApprovalMutationData,
  type ApprovalStatus,
  type DecideApprovalInput,
  type RequestRevisionPayload,
} from '../schemas/approval.schema'

export class ApprovalApiError extends Error {
  readonly status: number
  readonly code: string
  readonly requestId: string | null

  constructor(input: { status: number; code: string; message: string; requestId?: string | null }) {
    super(input.message)
    this.name = 'ApprovalApiError'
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
      typeof errorObj?.message === 'string' ? errorObj.message : 'Permintaan persetujuan gagal'
    throw new ApprovalApiError({ status: response.status, code, message, requestId })
  }

  return { data: parser(payload?.data), requestId }
}

export async function fetchApprovals(params: {
  status?: ApprovalStatus | 'all'
  limit?: number
  offset?: number
}): Promise<ApprovalListData> {
  const search = new URLSearchParams({
    limit: String(params.limit ?? 20),
    offset: String(params.offset ?? 0),
  })
  if (params.status) search.set('status', params.status)
  const response = await fetch(`/bff/approval?${search.toString()}`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => approvalListDataSchema.parse(raw))
  return parsed.data
}

export async function submitApprovalDecision(
  input: DecideApprovalInput,
  idempotencyKey: string,
): Promise<ApprovalMutationData> {
  const response = await fetch('/bff/approval/requests', {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      'Idempotency-Key': idempotencyKey,
    },
    body: JSON.stringify(input),
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => approvalMutationDataSchema.parse(raw))
  return parsed.data
}

export async function submitRevisionRequest(
  approvalId: string,
  input: RequestRevisionPayload,
  idempotencyKey: string,
): Promise<ApprovalMutationData> {
  const response = await fetch(`/bff/approvals/${encodeURIComponent(approvalId)}/revision`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      'Idempotency-Key': idempotencyKey,
    },
    body: JSON.stringify(input),
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => approvalMutationDataSchema.parse(raw))
  return parsed.data
}

export async function lookupApprovalRequest(requestId: string) {
  const response = await fetch(`/bff/approval/requests/${encodeURIComponent(requestId)}`, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    cache: 'no-store',
  })
  const parsed = await parseEnvelope(response, (raw) => approvalLookupDataSchema.parse(raw))
  return parsed.data
}
