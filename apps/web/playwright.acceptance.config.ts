import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './acceptance',
  workers: 1,
  use: {
    ...devices['Desktop Chrome'],
    baseURL: process.env.E2E_BASE_URL ?? 'http://127.0.0.1:3000',
    trace: 'off',
    screenshot: 'off',
    video: 'off',
  },
})
