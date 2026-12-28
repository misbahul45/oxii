function expectedBrowserOrigin(request: Request): string | null {
  if (process.env.OXII_API_INTERNAL_URL || process.env.VERCEL === '1') {
    try {
      const publicUrl = new URL(process.env.WEB_BASE_URL ?? '')
      const production =
        process.env.NODE_ENV === 'production' ||
        process.env.APP_ENV === 'production' ||
        process.env.APP_ENV === 'preview'
      if (publicUrl.protocol !== 'https:' && (production || publicUrl.protocol !== 'http:')) {
        return null
      }
      if (
        publicUrl.username ||
        publicUrl.password ||
        publicUrl.pathname !== '/' ||
        publicUrl.search ||
        publicUrl.hash
      ) {
        return null
      }
      return publicUrl.origin
    } catch {
      return null
    }
  }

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
  return `${requestUrl.protocol}//${expectedHost}`
}

export function isSameOriginRequest(request: Request): boolean {
  const expectedOrigin = expectedBrowserOrigin(request)
  if (expectedOrigin === null) return false

  const origin = request.headers.get('origin')
  if (origin) {
    try {
      return new URL(origin).origin === expectedOrigin
    } catch {
      return false
    }
  }
  const fetchSite = request.headers.get('sec-fetch-site')
  if (fetchSite) return fetchSite === 'same-origin'
  const referer = request.headers.get('referer')
  if (referer) {
    try {
      return new URL(referer).origin === expectedOrigin
    } catch {
      return false
    }
  }
  return false
}
