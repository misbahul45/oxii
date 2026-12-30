import { errorResponse, getRequestId } from '@/lib/api/http'
import { PURPOSE_PARAM_PATTERN } from '@/features/settings-security/schemas/settings-security.schema'
import { proxyAuthenticatedGet } from '@/features/settings-security/server/bff-proxy'

export async function GET(
  request: Request,
  context: { params: Promise<{ purpose: string }> },
): Promise<Response> {
  const { purpose } = await context.params
  if (!PURPOSE_PARAM_PATTERN.test(purpose)) {
    return errorResponse(
      400,
      'VALIDATION_ERROR',
      'Invalid processing purpose parameter',
      getRequestId(request),
    )
  }
  return proxyAuthenticatedGet(
    request,
    `/api/v1/settings-security/consents/${encodeURIComponent(purpose)}/enforcement`,
  )
}
