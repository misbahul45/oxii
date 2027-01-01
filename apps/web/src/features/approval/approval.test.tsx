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
  usePathname: () => '/approval',
  useRouter: () => ({ replace: vi.fn(), push: vi.fn(), refresh: vi.fn() }),
}))
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))

import { GET as listBff } from '@/app/bff/approval/route'
import { POST as decideBff } from '@/app/bff/approval/requests/route'
import { GET as lookupBff } from '@/app/bff/approval/requests/[requestId]/route'
import { POST as revisionBff } from '@/app/bff/approvals/[approvalId]/revision/route'
import { createSessionPayload, signSessionToken } from '@/lib/auth/session-token'

import { ApprovalPage } from './components/approval-page'
import { ApprovalRevisionPage } from './components/approval-revision-page'
import {
  formatApprovalError,
  formatApprovalMoney,
  formatApprovalStatus,
  formatEvidenceLabel,
  formatOutcomeLabel,
  formatRiskLevel,
  isHighRiskItem,
  shortHash,
} from './lib/approval-format'
import { decideApprovalSchema, requestRevisionSchema } from './schemas/approval.schema'

const TENANT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const REQ_ID = '5e6f7a8b-9c0d-4e1f-a2b3-4c5d6e7f8a9b'
const MISSING_ID = '6f7a8b9c-0d1e-4f2a-b3c4-5d6e7f8a9b0c'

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
      backendToken: 'backend-token-apr-0123456789',
      user: {
        id: '8c1f4a2b-7d3e-4f6a-9b8c-2e1d0a5f6b7c',
        tenant_id: TENANT_ID,
        email: 'u@oxii.test',
        role: 'USER',
      },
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

describe('approval formatters and validation', () => {
  it('distinguishes IDEMPOTENCY_CONFLICT from VERSION_CONFLICT on HTTP 409', () => {
    expect(formatApprovalError('IDEMPOTENCY_CONFLICT', 409)).toContain('duplikat')
    expect(formatApprovalError('VERSION_CONFLICT', 409)).toContain('Muat ulang')
  })

  it('rejects client-supplied reauthenticated_at in decideApprovalSchema', () => {
    const forged = decideApprovalSchema.safeParse({
      approval_id: REQ_ID,
      decision: 'approved',
      expected_version: 1,
      payload_version: 1,
      payload_hash: 'a'.repeat(64),
      policy_version: 'v1',
      reauthenticated_at: new Date().toISOString(),
    })
    expect(forged.success).toBe(false)
  })

  it('maps labels and financial risk thresholds accurately', () => {
    expect(formatApprovalStatus('pending')).toBe('Menunggu tinjauan')
    expect(formatApprovalStatus('toString')).toBe('Status tidak diketahui')
    expect(formatRiskLevel('high')).toBe('Risiko tinggi')
    expect(formatOutcomeLabel('approved_pending_execution')).toBe('Menunggu eksekusi')
    expect(formatOutcomeLabel('revision_pending')).toBe('Revisi diminta')
    expect(formatEvidenceLabel('margin_after')).toBe('Margin setelah perubahan')
    expect(formatEvidenceLabel('expected_roas')).toBe('Estimasi ROAS')
    expect(formatEvidenceLabel('risk_note')).toBe('Catatan risiko')
    expect(formatEvidenceLabel('custom_metric')).toBe('Custom metric')
    expect(isHighRiskItem('low', false, 10_000_000, 'IDR')).toBe(true)
    expect(isHighRiskItem('low', false, 999, 'USD')).toBe(false)
    expect(shortHash('a'.repeat(64))).toBe(`${'a'.repeat(8)}...${'a'.repeat(8)}`)
    expect(formatApprovalMoney('250000', 'IDR')).toContain('250.000')
    expect(
      requestRevisionSchema.safeParse({
        expected_version: 1,
        payload_version: 1,
        payload_hash: 'a'.repeat(64),
        reason: 'ab',
      }).success,
    ).toBe(false)
  })
})

describe('approval BFF auth-first guards', () => {
  it('returns 401 no-store for unauthenticated calls on all 4 routes', async () => {
    expect((await listBff(new Request('http://localhost/bff/approval'))).status).toBe(401)
    expect(
      (await decideBff(new Request('http://localhost/bff/approval/requests', { method: 'POST' })))
        .status,
    ).toBe(401)
    expect(
      (
        await lookupBff(new Request('http://localhost/bff/approval/requests/req-12345678'), {
          params: Promise.resolve({ requestId: 'req-12345678' }),
        })
      ).status,
    ).toBe(401)
    expect(
      (
        await revisionBff(
          new Request(`http://localhost/bff/approvals/${REQ_ID}/revision`, { method: 'POST' }),
          { params: Promise.resolve({ approvalId: REQ_ID }) },
        )
      ).status,
    ).toBe(401)
  })

  it('rejects cross-site CSRF and proxies authenticated GET with no-store', async () => {
    await mockAuthCookie()
    const bad = await decideBff(
      new Request('http://localhost/bff/approval/requests', {
        method: 'POST',
        headers: { Origin: 'https://evil.example', 'Idempotency-Key': crypto.randomUUID() },
        body: '{}',
      }),
    )
    expect(bad.status).toBe(403)

    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ data: { items: [], total: 0 }, request_id: 'req-12345678' }), {
        status: 200,
        headers: { 'x-request-id': 'req-12345678' },
      }),
    )
    const ok = await listBff(new Request('http://localhost/bff/approval'))
    expect(ok.status).toBe(200)
    expect(ok.headers.get('cache-control')).toContain('no-store')
  })
})

describe('ApprovalRevisionPage wrong-target safeguard', () => {
  it('never falls back to items[0] when explicit approvalId is missing', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          data: {
            tenant_id: TENANT_ID,
            items: [
              {
                id: REQ_ID,
                tenant_id: TENANT_ID,
                action_type: 'price_update',
                title: 'Usulan lain yang salah target',
                summary: 'Jangan pernah dipilih',
                risk_level: 'low',
                estimated_cost_amount: '100000',
                currency: 'IDR',
                evidence: {},
                payload: { sku: 'OTHER' },
                payload_version: 1,
                payload_hash: 'b'.repeat(64),
                policy_version: 'v1',
                status: 'pending',
                version: 1,
                proposed_by: 'ai_copilot',
                expires_at: '2027-12-31T00:00:00Z',
                reauth_required: false,
                last_decision_id: null,
                last_reason: null,
                created_at: '2026-12-30T10:00:00Z',
                updated_at: '2026-12-30T10:00:00Z',
              },
            ],
            recent_decisions: [],
            total: 1,
            pending_count: 1,
            limit: 50,
            offset: 0,
          },
          request_id: 'req-list-apr',
        }),
        { status: 200 },
      ),
    )

    render(<ApprovalRevisionPage approvalId={MISSING_ID} />, { wrapper: makeWrapper() })
    await waitFor(() =>
      expect(
        screen.getByText(/Usulan tidak ditemukan atau sudah tidak menunggu tinjauan/i),
      ).toBeVisible(),
    )
    expect(screen.queryByText('Usulan lain yang salah target')).not.toBeInTheDocument()
  })
})

describe('ApprovalPage component', () => {
  it('renders main landmark, formatted nested evidence, decision history title, and reauth logout CTA', async () => {
    const nowIso = new Date().toISOString()
    const expiresIso = new Date(Date.now() + 6 * 60 * 60 * 1000).toISOString()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url =
        typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url
      if (url.startsWith('/bff/approval?')) {
        return new Response(
          JSON.stringify({
            data: {
              tenant_id: TENANT_ID,
              items: [
                {
                  id: REQ_ID,
                  tenant_id: TENANT_ID,
                  action_type: 'price_update',
                  title: 'Diskon Besar Akhir Pekan',
                  summary: 'Perubahan harga berisiko tinggi',
                  risk_level: 'high',
                  estimated_cost_amount: '15000000',
                  currency: 'IDR',
                  evidence: {
                    margin_after: { pct: 12, risk_note: 'Menipis' },
                    expected_roas: 3.4,
                  },
                  payload: { sku: 'SKU-HI-1' },
                  payload_version: 1,
                  payload_hash: 'a'.repeat(64),
                  policy_version: 'v1',
                  status: 'pending',
                  version: 1,
                  proposed_by: 'ai_copilot',
                  expires_at: expiresIso,
                  reauth_required: true,
                  last_decision_id: null,
                  last_reason: null,
                  created_at: nowIso,
                  updated_at: nowIso,
                },
              ],
              recent_decisions: [
                {
                  id: MISSING_ID,
                  tenant_id: TENANT_ID,
                  approval_request_id: REQ_ID,
                  decided_by_user_id: null,
                  decision: 'revision_requested',
                  payload_version: 1,
                  payload_hash: 'a'.repeat(64),
                  policy_version: 'v1',
                  request_version: 2,
                  reason: 'Perlu bukti margin tambahan',
                  reauthenticated_at: null,
                  event_name: 'approval.revision_requested.v1',
                  correlation_id: 'req-hist-01',
                  outcome_status: 'revision_pending',
                  decided_at: nowIso,
                  proposal_title: 'Promo Bundling Mei',
                  proposal_summary: 'Diskon paket 3 item',
                },
              ],
              total: 1,
              pending_count: 1,
              limit: 20,
              offset: 0,
            },
            request_id: 'req-list-page',
          }),
          { status: 200 },
        )
      }
      return new Response(
        JSON.stringify({
          error: {
            code: 'FORBIDDEN',
            message: 'Recent re-authentication is required for high-risk approval',
          },
          request_id: 'req-reauth-deny',
        }),
        { status: 403 },
      )
    })

    const user = userEvent.setup()
    render(<ApprovalPage />, { wrapper: makeWrapper() })

    await waitFor(() => expect(screen.getByText('Diskon Besar Akhir Pekan')).toBeVisible())
    expect(document.querySelector('main')).not.toBeNull()
    expect(screen.getByText('Isi payload yang akan dijalankan')).toBeVisible()
    expect(screen.queryByText('[object Object]')).not.toBeInTheDocument()
    expect(screen.getByText(/Catatan risiko: Menipis/)).toBeVisible()
    expect(screen.getByText('Promo Bundling Mei')).toBeVisible()
    expect(screen.getByText('Revisi diminta')).toBeVisible()
    expect(screen.getByText('Alasan: Perlu bukti margin tambahan')).toBeVisible()

    await user.click(screen.getByRole('button', { name: 'Konfirmasi & Setujui' }))
    await user.click(screen.getByRole('checkbox'))
    await user.click(screen.getByRole('button', { name: 'Konfirmasi Setuju' }))

    await waitFor(() =>
      expect(
        screen.getByRole('button', { name: 'Keluar & masuk kembali untuk verifikasi' }),
      ).toBeVisible(),
    )
  })
})
