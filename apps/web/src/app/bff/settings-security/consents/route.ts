import { proxyAuthenticatedGet } from '@/features/settings-security/server/bff-proxy'

export async function GET(request: Request): Promise<Response> {
  const url = new URL(request.url)
  const rawLimit = url.searchParams.get('limit')
  const parsed = rawLimit ? Number.parseInt(rawLimit, 10) : 50
  const limit = Number.isFinite(parsed) ? Math.max(1, Math.min(parsed, 100)) : 50
  return proxyAuthenticatedGet(request, `/api/v1/settings-security/consents?limit=${limit}`)
}
