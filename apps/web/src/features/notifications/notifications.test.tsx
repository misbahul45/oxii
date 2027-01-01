import '@testing-library/jest-dom/vitest'
import type { ReactNode } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('server-only', () => ({}))

const cookiesMock = vi.hoisted(() => vi.fn())
vi.mock('next/headers', () => ({ cookies: () => cookiesMock() }))
vi.mock('next/navigation', () => ({
  usePathname: () => '/notifications',
  useRouter: () => ({ replace: vi.fn(), push: vi.fn(), refresh: vi.fn() }),
}))
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))

import { GET as listBff } from '@/app/bff/notifications/route'
import { POST as readBff } from '@/app/bff/notifications/requests/route'
import { GET as lookupBff } from '@/app/bff/notifications/requests/[requestId]/route'
import { GET as getPrefsBff, POST as postPrefsBff } from '@/app/bff/notifications/preferences/route'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'

import { NotificationsPage } from './components/notifications-page'
import {
  formatCategoryLabel,
  formatChannelLabel,
  formatNotificationError,
  formatNotificationStatus,
  formatPriorityLabel,
  sanitizeActionUrl,
} from './lib/notification-format'
import { updateNotificationPreferencesSchema } from './schemas/notifications.schema'

const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const USER_ID = '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c'
const NOTIF_ID = '4d5e6f7a-8b9c-4d0e-9f1a-3b4c5d6e7f8a'

function makeWrapper() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={client}>{children}</QueryClientProvider>
  }
}

async function mockAuthCookie() {
  process.env.SESSION_SECRET = 'test-session-secret-0123456789abcdef'
  const token = await signSessionToken(
    createSessionPayload({
      backendToken: 'backend-token-ntf-0123456789',
      user: { id: USER_ID, tenant_id: TENANT_ID, email: 'u@oxii.test', role: 'USER' },
      ttlSeconds: 3600,
    }),
    process.env.SESSION_SECRET,
  )
  cookiesMock.mockResolvedValue({
    get: (name: string) => (name === 'oxii_session' ? { value: token } : undefined),
  })
}

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

beforeEach(() => {
  process.env.OXII_API_URL = 'http://api.test'
  process.env.INTERNAL_API_SECRET = 'internal-secret'
  cookiesMock.mockResolvedValue({ get: () => undefined })
})

describe('notifications formatters and validation', () => {
  it('distinguishes IDEMPOTENCY_CONFLICT from VERSION_CONFLICT on HTTP 409', () => {
    expect(formatNotificationError('IDEMPOTENCY_CONFLICT', 409)).toContain('duplikat')
    expect(formatNotificationError('VERSION_CONFLICT', 409)).toContain('Muat ulang')
  })

  it('maps labels safely and blocks control characters in action URLs', () => {
    expect(formatCategoryLabel('approval_requests')).toBe('Permintaan persetujuan')
    expect(formatCategoryLabel('toString')).toBe('Kategori lainnya')
    expect(formatChannelLabel('__proto__')).toBe('Kanal lainnya')
    expect(formatPriorityLabel('critical')).toBe('Kritis')
    expect(formatNotificationStatus('unread')).toBe('Belum dibaca')
    expect(sanitizeActionUrl('/automation-policy')).toBe('/automation-policy')
    expect(sanitizeActionUrl('/\t/evil.example')).toBeNull()
    expect(sanitizeActionUrl('/\n/evil.example')).toBeNull()
    expect(sanitizeActionUrl('')).toBeNull()
    expect(sanitizeActionUrl('javascript:alert(1)')).toBeNull()
    expect(sanitizeActionUrl('//evil.example')).toBeNull()
  })

  it('rejects unknown categories and unavailable channels', () => {
    expect(
      updateNotificationPreferencesSchema.safeParse({
        preferences: [{ category: 'unknown', channel: 'in_app', enabled: false }],
      }).success,
    ).toBe(false)
    expect(
      updateNotificationPreferencesSchema.safeParse({
        preferences: [{ category: 'approval_requests', channel: 'sms', enabled: true }],
      }).success,
    ).toBe(false)
  })
})

describe('notifications BFF auth-first guards', () => {
  it('returns 401 no-store for unauthenticated calls on all 5 handlers', async () => {
    expect((await listBff(new Request('http://localhost/bff/notifications'))).status).toBe(401)
    expect(
      (
        await readBff(
          new Request('http://localhost/bff/notifications/requests', { method: 'POST' }),
        )
      ).status,
    ).toBe(401)
    expect(
      (
        await lookupBff(new Request('http://localhost/bff/notifications/requests/req-12345678'), {
          params: Promise.resolve({ requestId: 'req-12345678' }),
        })
      ).status,
    ).toBe(401)
    expect(
      (await getPrefsBff(new Request('http://localhost/bff/notifications/preferences'))).status,
    ).toBe(401)
    expect(
      (
        await postPrefsBff(
          new Request('http://localhost/bff/notifications/preferences', { method: 'POST' }),
        )
      ).status,
    ).toBe(401)
  })

  it('rejects cross-site CSRF and proxies authenticated GET with no-store', async () => {
    await mockAuthCookie()
    const badCsrf = await readBff(
      new Request('http://localhost/bff/notifications/requests', {
        method: 'POST',
        headers: { Origin: 'https://evil.example', 'Idempotency-Key': crypto.randomUUID() },
        body: '{}',
      }),
    )
    expect(badCsrf.status).toBe(403)

    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          data: {
            tenant_id: TENANT_ID,
            items: [],
            total: 0,
            unread_count: 0,
            limit: 20,
            offset: 0,
          },
          request_id: 'req-12345678',
        }),
        { status: 200, headers: { 'x-request-id': 'req-12345678' } },
      ),
    )
    const ok = await listBff(new Request('http://localhost/bff/notifications'))
    expect(ok.status).toBe(200)
    expect(ok.headers.get('cache-control')).toContain('no-store')
  })
})

describe('NotificationsPage component', () => {
  it('renders unread notification and reuses Idempotency-Key on retry', async () => {
    const keys: string[] = []
    let attempt = 0
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input)
      if (url.startsWith('/bff/notifications?')) {
        return new Response(
          JSON.stringify({
            data: {
              tenant_id: TENANT_ID,
              items: [
                {
                  id: NOTIF_ID,
                  tenant_id: TENANT_ID,
                  user_id: USER_ID,
                  category: 'approval_requests',
                  channel: 'in_app',
                  priority: 'high',
                  title: 'Tinjau usulan baru',
                  body: 'Ada perubahan harga menunggu konfirmasi.',
                  action_url: null,
                  status: 'unread',
                  read_at: null,
                  version: 1,
                  created_at: '2026-12-30T10:00:00Z',
                },
              ],
              total: 1,
              unread_count: 1,
              limit: 20,
              offset: 0,
            },
            request_id: 'req-list-0001',
          }),
          { status: 200 },
        )
      }
      attempt += 1
      keys.push(new Headers(init?.headers).get('Idempotency-Key') ?? '')
      if (attempt === 1) {
        return new Response(
          JSON.stringify({
            error: { code: 'UPSTREAM_TIMEOUT', message: 'Timeout' },
            request_id: 'r1',
          }),
          { status: 504 },
        )
      }
      return new Response(
        JSON.stringify({
          data: {
            notification: {
              id: NOTIF_ID,
              tenant_id: TENANT_ID,
              user_id: USER_ID,
              category: 'approval_requests',
              channel: 'in_app',
              priority: 'high',
              title: 'Tinjau usulan baru',
              body: 'Ada perubahan harga menunggu konfirmasi.',
              action_url: null,
              status: 'read',
              read_at: '2026-12-30T10:01:00Z',
              version: 2,
              created_at: '2026-12-30T10:00:00Z',
            },
            unread_count: 0,
            status: 'read',
            event_name: 'notifications.read.v1',
            correlation_id: 'req-read-0001',
            changed: true,
            replayed: false,
          },
          request_id: 'req-read-0001',
        }),
        { status: 200 },
      )
    })

    const user = userEvent.setup()
    render(<NotificationsPage />, { wrapper: makeWrapper() })

    await waitFor(() => expect(screen.getByText('Tinjau usulan baru')).toBeVisible())
    expect(document.querySelector('main')).not.toBeNull()
    expect(screen.getByTestId('unread-count')).toHaveTextContent('1')
    expect(screen.getByRole('button', { name: 'Semua' })).toHaveAttribute('aria-pressed', 'true')

    await user.click(screen.getByRole('button', { name: 'Tandai dibaca: Tinjau usulan baru' }))
    await waitFor(() => expect(attempt).toBe(1))
    await user.click(screen.getByRole('button', { name: 'Tandai dibaca: Tinjau usulan baru' }))
    await waitFor(() => expect(attempt).toBe(2))
    expect(keys[0]).toBeTruthy()
    expect(keys[0]).toBe(keys[1])
  })
})
