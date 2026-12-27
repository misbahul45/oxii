export function isSameOriginRequest(request: Request): boolean {
  const requestUrl = new URL(request.url)
  const origin = request.headers.get('origin')
  if (origin) {
    try {
      const originUrl = new URL(origin)
      return originUrl.protocol === requestUrl.protocol && originUrl.host === requestUrl.host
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
      return refererUrl.protocol === requestUrl.protocol && refererUrl.host === requestUrl.host
    } catch {
      return false
    }
  }
  return false
}
