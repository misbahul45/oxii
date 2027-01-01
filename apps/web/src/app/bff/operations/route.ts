import { z } from 'zod'
import { fieldsFor } from '@/features/operations/forms'
import { resolveEndpoint } from '@/features/operations/routes'
import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'

const slug = z.string().trim().min(1).max(100)
const read = z.strictObject({
  area: z.enum(['commerce', 'growth', 'insights']),
  workspace_slug: slug,
})
const values = z.object({ workspace_slug: slug }).catchall(z.json())
const setup = z.array(z.strictObject({ code: z.string(), name: z.string() })).min(1)
const product = { product_id: z.uuid(), quantity: z.number().positive() }
const mutation = z
  .strictObject({ operation: z.string(), target: z.uuid().optional(), values })
  .refine(({ operation, values }) => {
    const { workspace_slug, ...body } = values
    if (!workspace_slug) return false
    if (operation === 'SET-LOCATION')
      return z.strictObject({ branches: setup }).safeParse(body).success
    if (operation === 'SET-SUPPLIER')
      return z.strictObject({ suppliers: setup }).safeParse(body).success
    const keys = new Set(fieldsFor(operation).map((field) => field.key))
    if (!Object.keys(body).every((key) => keys.has(key))) return false
    if (body.items === undefined) return true
    const line =
      operation === 'PUR-002'
        ? z.strictObject({ product_id: z.uuid(), received_quantity: z.number().positive() })
        : operation === 'PUR-001'
          ? z.strictObject({ ...product, unit_price: z.number().nonnegative() })
          : z.strictObject(product)
    return z.array(line).min(1).safeParse(body.items).success
  })
const payload = z.record(z.string(), z.json())

async function forward(path: string, requestId: string, body?: unknown, key?: string) {
  const session = await getSession()
  if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  const response = await backendFetch<unknown>(path, {
    backendToken: session.token,
    ...(key ? { method: 'POST', body, headers: { 'Idempotency-Key': key } } : {}),
  })
  const parsed = payload.safeParse(response.data)
  if (!parsed.success)
    return errorResponse(502, 'UPSTREAM_INVALID_RESPONSE', 'Invalid business response', requestId)
  return jsonResponse(
    { data: parsed.data, request_id: response.requestId ?? requestId },
    response.status,
    requestId,
  )
}
export async function GET(request: Request) {
  const id = getRequestId(request)
  const parsed = parseSearchParams(request, read, id)
  if (!parsed.ok) return parsed.response
  const { area, workspace_slug } = parsed.data
  try {
    return await forward('/api/v1/' + area + '?' + new URLSearchParams({ workspace_slug }), id)
  } catch (error) {
    return handleRouteError(error, id)
  }
}
export async function POST(request: Request) {
  return handleIdempotentMutation({
    request,
    schema: mutation,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const path = resolveEndpoint(body.operation, body.target)
      if (!path) return errorResponse(422, 'VALIDATION_ERROR', 'Invalid operation', requestId)
      return forward(path, requestId, body.values, idempotencyKey)
    },
  })
}
