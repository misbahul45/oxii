import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import {
  workspaceBranchUpdateBodySchema,
  workspaceIdSchema,
} from '@/features/workspace/schemas/workspace.schema'

export async function PATCH(
  request: Request,
  context: { params: Promise<{ branchId: string }> },
): Promise<Response> {
  const { branchId } = await context.params
  return handleIdempotentMutation({
    request,
    schema: workspaceBranchUpdateBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const idResult = workspaceIdSchema.safeParse(branchId)
      if (!idResult.success) {
        return errorResponse(400, 'INVALID_BRANCH_ID', 'Branch id must be a valid UUID', requestId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/workspaces/current/branches/${encodeURIComponent(idResult.data)}`,
        {
          method: 'PATCH',
          body,
          backendToken: session.token,
          headers: { 'Idempotency-Key': idempotencyKey },
        },
      )
      return jsonResponse(
        { data: result.data, request_id: result.requestId ?? requestId },
        200,
        requestId,
      )
    },
  })
}
