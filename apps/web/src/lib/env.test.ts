import { describe, expect, it, vi } from 'vitest'

import { getServerConfig } from './env'

vi.mock('server-only', () => ({}))

describe('server API URL', () => {
  it('allows slow first requests on Vercel while keeping local requests bounded', () => {
    const local = { NODE_ENV: 'test', OXII_API_INTERNAL_URL: 'https://api.example' } as const
    expect(getServerConfig({ ...local, VERCEL: '1' }).timeoutMs).toBe(30_000)
    expect(getServerConfig(local).timeoutMs).toBe(8000)
  })

  it('uses the deployment binding ahead of a separately configured API URL', () => {
    const config = getServerConfig({
      NODE_ENV: 'test',
      OXII_API_INTERNAL_URL: 'https://same-deployment.example/',
      API_URL: 'https://old-api.example',
    })

    expect(config.apiUrl).toBe('https://same-deployment.example')
  })

  it('requires a deployment binding on Vercel instead of falling back to an old API', () => {
    expect(() =>
      getServerConfig({ NODE_ENV: 'test', VERCEL: '1', API_URL: 'https://old-api.example' }),
    ).toThrow('OXII_API_INTERNAL_URL is required')
  })

  it('keeps the configured API origin for independent local services', () => {
    expect(getServerConfig({ NODE_ENV: 'test', API_URL: 'http://api:8000' }).apiUrl).toBe(
      'http://api:8000',
    )
  })
})
