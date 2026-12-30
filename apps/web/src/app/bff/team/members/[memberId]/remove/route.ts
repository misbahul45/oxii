import { backendFetch } from '@/lib/api/backend'
import { errorResponse, jsonResponse } from '@/lib/api/http'
import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { getSession } from '@/lib/auth/session'
import { teamIdSchema, teamRemoveMemberBodySchema } from '@/features/team/schemas/team.schema'

export async function POST(
  request: Request,
  context: { params: Promise<{ memberId: string }> },
): Promise<Response> {
  const { memberId } = await context.params
  return handleIdempotentMutation({
    request,
    schema: teamRemoveMemberBodySchema,
    execute: async ({ body, idempotencyKey, requestId }) => {
      const session = await getSession()
      if (!session) {
        return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
      }
      const idResult = teamIdSchema.safeParse(memberId)
      if (!idResult.success) {
        return errorResponse(400, 'INVALID_MEMBER_ID', 'Member id must be a valid UUID', requestId)
      }
      const result = await backendFetch<unknown>(
        `/api/v1/team/members/${encodeURIComponent(idResult.data)}/remove`,
        {
          method: 'POST',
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
