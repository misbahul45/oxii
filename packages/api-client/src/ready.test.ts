import axios from 'axios'
import { afterEach, expect, test } from 'bun:test'
import { readyCheckReadyGet } from './generated/oxii'

const originalAdapter = axios.defaults.adapter

afterEach(() => {
  axios.defaults.adapter = originalAdapter
})

test('readiness client calls the /ready endpoint', async () => {
  let requestedUrl: string | undefined
  axios.defaults.adapter = async (config) => {
    requestedUrl = config.url
    return {
      data: { status: 'ready' },
      status: 200,
      statusText: 'OK',
      headers: {},
      config,
    }
  }

  const response = await readyCheckReadyGet()

  expect(requestedUrl).toBe('/ready')
  expect(response.data).toEqual({ status: 'ready' })
})
