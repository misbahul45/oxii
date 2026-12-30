import { errorResponse, getRequestId } from '@/lib/api/http'
import { REQUEST_ID_PARAM_PATTERN } from '@/features/settings-security/schemas/settings-security.schema'
import { proxyAuthenticatedGet } from '@/features/settings-security/server/bff-proxy'

export async function GET(
  request: Request,
  context: { params: Promise<{ requestId: string }> },
): Promise<Response> {
  const { requestId } = await context.params
  if (!REQUEST_ID_PARAM_PATTERN.test(requestId)) {
    return errorResponse(
      400,
      'VALIDATION_ERROR',
      'Invalid request ID parameter',
      getRequestId(request),
    )
  }
  return proxyAuthenticatedGet(
    request,
    `/api/v1/settings-security/requests/${encodeURIComponent(requestId)}`,
  )
}
