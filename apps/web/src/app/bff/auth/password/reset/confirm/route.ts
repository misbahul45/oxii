import { errorResponse, getRequestId } from '@/lib/api/http'

export async function POST(request: Request): Promise<Response> {
  return errorResponse(
    410,
    'PASSWORD_RESET_DISABLED',
    'Password reset is no longer available. Sign in with your password instead.',
    getRequestId(request),
  )
}
