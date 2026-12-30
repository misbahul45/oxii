import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { knowledgeArchiveBodySchema } from '@/features/knowledge/schemas/knowledge.schema'

export async function POST(
  request: Request,
  { params }: { params: Promise<{ documentId: string }> },
): Promise<Response> {
  const { documentId } = await params
  return handleIdempotentMutation({
    request,
    schema: knowledgeArchiveBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      if (body.document_id !== documentId) {
        return errorResponse(400, 'VALIDATION_ERROR', 'Document id mismatch', requestId)
      }
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/knowledge/documents/${encodeURIComponent(documentId)}/archive`,
        {
          method: 'POST',
          body: { workspace_slug: body.workspace_slug, version_id: body.version_id },
          backendToken: session.token,
          headers: { 'Idempotency-Key': idempotencyKey },
        },
      )
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? requestId },
        result.status,
        requestId,
      )
    },
  })
}
