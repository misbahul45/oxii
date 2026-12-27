import { BackendError, backendFetch } from '@/lib/api/backend'
import { buildSystemStatus, type ProbeResult } from '@/lib/api/health-normalize'
import { errorResponse, getRequestId, jsonResponse } from '@/lib/api/http'
import { handleRouteError } from '@/lib/api/route-error'
import { getSession } from '@/lib/auth/session'
import { getServerConfig } from '@/lib/env'

async function probe(path: string, backendToken?: string): Promise<ProbeResult> {
  try {
    const result = await backendFetch<unknown>(path, { backendToken })
    return { ok: true, data: result.data }
  } catch (error) {
    if (error instanceof BackendError) {
      return { ok: false, status: error.status, code: error.code }
    }
    return { ok: false, status: 503, code: 'UPSTREAM_UNAVAILABLE' }
  }
}

export async function GET(request: Request): Promise<Response> {
  const requestId = getRequestId(request)
  const session = await getSession()
  if (!session) {
    return errorResponse(401, 'UNAUTHENTICATED', 'Authentication required', requestId)
  }
  try {
    const config = getServerConfig()
    const [health, ready, system] = await Promise.all([
      probe('/health', session.token),
      probe('/ready', session.token),
      probe('/api/v1/system/status', session.token),
    ])
    const status = buildSystemStatus({
      health,
      ready,
      system,
      fallback: { environment: config.appEnv, appVersion: config.appVersion },
    })
    return jsonResponse({ data: status, request_id: requestId }, 200, requestId)
  } catch (error) {
    return handleRouteError(error, requestId)
  }
}
