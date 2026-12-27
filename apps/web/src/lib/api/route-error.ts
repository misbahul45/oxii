import 'server-only'

import { BackendError } from './backend'
import { errorResponse } from './http'

export class RouteError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'RouteError'
    this.status = status
    this.code = code
  }
}

export function handleRouteError(error: unknown, requestId: string): Response {
  if (error instanceof RouteError) {
    return errorResponse(error.status, error.code, error.message, requestId)
  }
  if (error instanceof BackendError) {
    const status = error.status
    if (status >= 400 && status < 500) {
      return errorResponse(status, error.code, error.message, error.requestId ?? requestId)
    }
    if (status === 504) {
      return errorResponse(504, 'UPSTREAM_TIMEOUT', 'The upstream service timed out', requestId)
    }
    return errorResponse(502, 'UPSTREAM_ERROR', 'The upstream service returned an error', requestId)
  }
  if (error instanceof Error && error.name === 'ServerConfigError') {
    return errorResponse(
      500,
      'CONFIGURATION_ERROR',
      'Server configuration is incomplete',
      requestId,
    )
  }
  return errorResponse(500, 'INTERNAL_ERROR', 'Unexpected server error', requestId)
}
