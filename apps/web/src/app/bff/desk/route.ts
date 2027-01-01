import { z } from 'zod'
import { getSession } from '@/lib/auth/session'
import { backendFetch } from '@/lib/api/backend'
import { handleRouteError } from '@/lib/api/route-error'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getRequestId, errorResponse, jsonResponse, parseSearchParams } from '@/lib/api/http'
import { command, destination, detail, lists } from '@/features/support/contract'

const query = z.strictObject({
  section: z.enum(['support', 'accounts', 'adjustments', 'tickets', 'requests']),
  id: z.uuid().optional(),
  offset: z.coerce.number().int().nonnegative().default(0),
})
async function send(path: string, id: string, schema: z.ZodType, body?: object, key?: string) {
  const session = await getSession()
  if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Silakan masuk.', id)
  if (session.role !== (path.startsWith('/support/') ? 'USER' : 'ADMIN'))
    return errorResponse(403, 'FORBIDDEN', 'Akses ditolak.', id)
  const result = await backendFetch<unknown>('/api/v1' + path, {
    backendToken: session.token,
    headers: { 'x-request-id': id, ...(key ? { 'Idempotency-Key': key } : {}) },
    ...(body ? { method: 'POST', body } : {}),
  })
  const parsed = schema.safeParse(result.data)
  if (!parsed.success)
    return errorResponse(502, 'UPSTREAM_INVALID_RESPONSE', 'Respons tidak valid.', id)
  return jsonResponse({ data: parsed.data, request_id: result.requestId ?? id }, 200, id)
}
export async function GET(request: Request) {
  const id = getRequestId(request)
  const parsed = parseSearchParams(request, query, id)
  if (!parsed.ok) return parsed.response
  const args = parsed.data
  const path = args.section === 'support' ? '/support/requests' : '/admin/' + args.section
  try {
    if (args.id) {
      if (!['support', 'tickets'].includes(args.section))
        return errorResponse(400, 'INVALID_SECTION', 'Pilih tiket.', id)
      return await send(path + '/' + args.id, id, detail)
    }
    return await send(path + '?limit=20&offset=' + args.offset, id, lists[args.section])
  } catch (error) {
    return handleRouteError(error, id)
  }
}
export async function POST(request: Request) {
  return handleIdempotentMutation({
    request,
    schema: command,
    execute: ({ body, requestId, idempotencyKey }) => {
      const [path, payload] = destination(body)
      return send(path, requestId, z.object({ event: z.string().min(1) }), payload, idempotencyKey)
    },
  })
}
