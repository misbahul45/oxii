import { z } from 'zod'
import { isSameOriginRequest } from '@/lib/api/csrf'
import { errorResponse, getRequestId, parseJsonBody } from '@/lib/api/http'
import { getSession } from '@/lib/auth/session'
import { getServerConfig } from '@/lib/env'

const command = z.strictObject({
  conversation_id: z.uuid(),
  revision_of: z.uuid().optional(),
  question: z.string().trim().min(1).max(2000),
})

async function forward(request: Request, body?: z.infer<typeof command>) {
  const id = getRequestId(request)
  const session = await getSession()
  if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Silakan masuk.', id)
  const config = getServerConfig()
  const headers = new Headers({ Authorization: 'Bearer ' + session.token })
  if (config.internalApiSecret) headers.set('x-internal-api-secret', config.internalApiSecret)
  if (body) {
    const key = z.uuid().safeParse(request.headers.get('idempotency-key'))
    if (!key.success) return errorResponse(400, 'INVALID_KEY', 'Permintaan tidak valid.', id)
    headers.set('Idempotency-Key', key.data)
    headers.set('Content-Type', 'application/json')
  }
  const upstream = await fetch(config.apiUrl + '/api/v1/copilot/runs', {
    method: request.method,
    headers,
    body: body && JSON.stringify(body),
    signal: AbortSignal.any([request.signal, AbortSignal.timeout(90000)]),
    cache: 'no-store',
  })
  if (!upstream.ok)
    return errorResponse(upstream.status, 'CHAT_UNAVAILABLE', 'Percakapan tidak tersedia.', id)
  return new Response(upstream.body, {
    headers: {
      'Content-Type': body ? 'text/event-stream' : 'application/json',
      'Cache-Control': 'private, no-store, no-transform',
      'X-Accel-Buffering': 'no',
    },
  })
}

export async function POST(request: Request) {
  const id = getRequestId(request)
  if (!isSameOriginRequest(request))
    return errorResponse(403, 'CSRF_REJECTED', 'Akses ditolak.', id)
  const input = await parseJsonBody(request, command, id)
  return input.ok ? forward(request, input.data) : input.response
}

export async function GET(request: Request) {
  return forward(request)
}

export async function PATCH(request: Request) {
  const id = getRequestId(request)
  if (!isSameOriginRequest(request))
    return errorResponse(403, 'CSRF_REJECTED', 'Akses ditolak.', id)
  const session = await getSession()
  if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Silakan masuk.', id)
  const parsed = await parseJsonBody(
    request,
    z.union([
      z.strictObject({ run_id: z.uuid(), approve_action: z.uuid() }),
      z.strictObject({
        run_id: z.uuid(),
        feedback: z
          .strictObject({
            rating: z.enum(['up', 'down']),
            reason: z.string().max(100),
            comment: z.string().max(1000),
          })
          .nullable(),
      }),
      z.strictObject({
        conversation_id: z.uuid(),
        title: z.string().trim().min(1).max(100),
        archived: z.boolean(),
      }),
    ]),
    id,
  )
  if (!parsed.ok) return parsed.response
  const { backendFetch } = await import('@/lib/api/backend')
  const result = await backendFetch('/api/v1/copilot/runs', {
    method: 'PATCH',
    body: parsed.data,
    backendToken: session.token,
  })
  return Response.json({ data: result.data })
}
