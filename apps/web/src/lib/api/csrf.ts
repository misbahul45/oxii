export function isSameOriginRequest(request: Request): boolean {
  const requestUrl = new URL(request.url)
  const host = request.headers.get('host')
  const localHosts = new Set([`localhost:${requestUrl.port}`, `127.0.0.1:${requestUrl.port}`])
  const expectedHost =
    process.env.NODE_ENV === 'development' &&
    process.env.APP_ENV === 'development' &&
    requestUrl.hostname === '0.0.0.0' &&
    host &&
    localHosts.has(host)
      ? host
      : requestUrl.host
  const origin = request.headers.get('origin')
  if (origin) {
    try {
      const originUrl = new URL(origin)
      return originUrl.protocol === requestUrl.protocol && originUrl.host === expectedHost
    } catch {
      return false
    }
  }
  const fetchSite = request.headers.get('sec-fetch-site')
  if (fetchSite) return fetchSite === 'same-origin'
  const referer = request.headers.get('referer')
  if (referer) {
    try {
      const refererUrl = new URL(referer)
      return refererUrl.protocol === requestUrl.protocol && refererUrl.host === expectedHost
    } catch {
      return false
    }
  }
  return false
}
