import { backendFetch } from '@/lib/api/backend'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import {
  confirmImportBodySchema,
  importIdSchema,
} from '@/features/import-sync/schemas/import-sync.schema'

export async function POST(
  request: Request,
  context: { params: Promise<{ importId: string }> },
): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  const { importId } = await context.params
  return handleIdempotentMutation({
    request,
    schema: confirmImportBodySchema,
    execute: async ({ body, idempotencyKey, requestId: reqId }) => {
      const idResult = importIdSchema.safeParse(importId)
      if (!idResult.success) {
        return errorResponse(400, 'INVALID_IMPORT_ID', 'Import ID tidak valid', reqId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/imports/${encodeURIComponent(idResult.data)}/confirm`,
        {
          method: 'POST',
          body,
          backendToken: session.token,
          headers: {
            'Idempotency-Key': idempotencyKey,
            'x-request-id': reqId,
          },
        },
      )
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? reqId },
        result.status,
        result.requestId ?? reqId,
      )
    },
  })
}
