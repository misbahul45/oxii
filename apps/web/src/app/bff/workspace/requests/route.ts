import { handleIdempotentMutation } from '@/lib/api/idempotent-mutation'
import { rotateWorkspaceSession } from '@/lib/auth/workspace-session'
import { workspaceSelectBodySchema } from '@/features/workspace/schemas/workspace.schema'

export async function POST(request: Request): Promise<Response> {
  return handleIdempotentMutation({
    request,
    schema: workspaceSelectBodySchema,
    execute: ({ body, idempotencyKey, requestId }) =>
      rotateWorkspaceSession({
        path: '/api/v1/workspace/requests',
        body,
        idempotencyKey,
        requestId,
      }),
  })
}
