import { readUpload, storeUpload } from '@/features/uploads/server'
import { downloadUpload } from '@/features/uploads/encrypted-storage'
import { backendFetch } from '@/lib/api/backend'
import { isSameOriginRequest } from '@/lib/api/csrf'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { publicUserSchema } from '@/lib/api/schemas'
import { getSession } from '@/lib/auth/session'

async function handleUpload(request: Request) {
  const id = getRequestId(request)
  if (request.method === 'POST' && !isSameOriginRequest(request))
    return errorResponse(403, 'FORBIDDEN', 'Invalid origin', id)
  try {
    const session = await getSession()
    if (!session) return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', id)
    const result = await backendFetch<unknown>('/api/v1/auth/me', { backendToken: session.token })
    const actor = publicUserSchema.safeParse(result.data)
    if (
      !actor.success ||
      actor.data.id !== session.sub ||
      actor.data.tenant_id !== session.tenant_id
    )
      return errorResponse(403, 'FORBIDDEN', 'Invalid session', id)
    if (request.method === 'GET' || request.method === 'HEAD')
      return await downloadUpload(request, actor.data.tenant_id, actor.data.id)
    const file = await readUpload(request)
    const data = await storeUpload(file, actor.data.tenant_id, actor.data.id)
    return jsonResponse({ data, request_id: id }, 201, id)
  } catch (error) {
    return handleRouteError(error, id)
  }
}

export { handleUpload as GET, handleUpload as POST }
