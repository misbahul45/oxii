import { afterEach, describe, expect, it, vi } from 'vitest'

const bffRequestMock = vi.hoisted(() => vi.fn())

vi.mock('@/lib/api/bff-client', () => ({
  bffRequest: bffRequestMock,
  BffError: class BffError extends Error {
    readonly status: number
    readonly code: string
    constructor(input: { status: number; code: string; message: string }) {
      super(input.message)
      this.name = 'BffError'
      this.status = input.status
      this.code = input.code
    }
  },
}))

import {
  connectIntegration,
  disconnectIntegration,
  getIntegrationConnection,
  listIntegrationConnections,
  listIntegrationProviders,
  lookupIntegrationRequest,
} from './api/integrations.api'
import {
  formatConsentPurpose,
  formatIntegrationState,
  formatScopeLabel,
  isWriteScopeDemand,
} from './lib/integrations-format'
import {
  connectIntegrationBodySchema,
  disconnectIntegrationBodySchema,
  integrationConnectionSchema,
  type IntegrationConnection,
} from './schemas/integrations.schema'

const SLUG = 'toko-maju'
const INTEGRATION_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const KEY = '6f1a4c62-9d4e-4c1b-9f8e-2b7d5a3c1e90'

const CONNECTION: IntegrationConnection = {
  integration_id: INTEGRATION_ID,
  provider: 'shopee_catalog',
  external_account_ref: 'shop-1',
  state: 'connected',
  status: 'connected',
  scopes: ['catalog:read'],
  requested_scopes: ['catalog:read'],
  pending_reason: null,
  consent: {
    purpose: 'optional_product_telemetry',
    decision: 'granted',
    consent_id: null,
    policy_version: '2026-01',
    version: 1,
    withdrawn_at: null,
  },
  secret_ref: 'vault://integrations/tenant/1',
  credential_revoked_at: null,
  connected_by: 'user-1',
  connected_at: '2026-01-01T10:00:00+00:00',
  disconnected_at: null,
  version: 1,
}

afterEach(() => {
  bffRequestMock.mockReset()
})

describe('integrations schemas', () => {
  it('validates connect body and rejects extra fields', () => {
    const parsed = connectIntegrationBodySchema.parse({
      workspace_slug: SLUG,
      provider: 'shopee_catalog',
      external_account_ref: 'shop-1',
      scopes: ['catalog:read'],
    })
    expect(parsed.scopes).toEqual(['catalog:read'])
    expect(
      connectIntegrationBodySchema.safeParse({
        workspace_slug: SLUG,
        provider: 'shopee_catalog',
        external_account_ref: 'shop-1',
        scopes: ['catalog:write'],
        extra: true,
      }).success,
    ).toBe(false)
    expect(
      connectIntegrationBodySchema.safeParse({
        workspace_slug: SLUG,
        provider: '',
        external_account_ref: 'shop-1',
      }).success,
    ).toBe(false)
  })

  it('requires expected_version on disconnect body', () => {
    expect(
      disconnectIntegrationBodySchema.safeParse({ workspace_slug: SLUG, expected_version: 0 })
        .success,
    ).toBe(false)
    const parsed = disconnectIntegrationBodySchema.parse({
      workspace_slug: SLUG,
      expected_version: 2,
    })
    expect(parsed.expected_version).toBe(2)
  })

  it('parses connection payloads', () => {
    const parsed = integrationConnectionSchema.parse(CONNECTION)
    expect(parsed.state).toBe('connected')
  })
})

describe('integrations api client', () => {
  it('lists providers through the bff', async () => {
    bffRequestMock.mockResolvedValue({
      items: [
        {
          provider: 'shopee_catalog',
          label: 'Shopee Catalog',
          description: 'desc',
          read_scopes: ['catalog:read'],
          write_scopes: ['catalog:write'],
          requested_scopes: ['catalog:read'],
          consent_purpose: 'optional_product_telemetry',
        },
      ],
      total: 1,
    })
    const providers = await listIntegrationProviders()
    expect(providers).toHaveLength(1)
    expect(bffRequestMock).toHaveBeenCalledWith(
      '/bff/integrations/providers',
      expect.objectContaining({ method: 'GET' }),
    )
  })

  it('lists connections with encoded workspace slug', async () => {
    bffRequestMock.mockResolvedValue({ items: [CONNECTION], total: 1 })
    const items = await listIntegrationConnections(SLUG)
    expect(items[0]?.integration_id).toBe(INTEGRATION_ID)
    expect(bffRequestMock.mock.calls[0]?.[0]).toBe(`/bff/integrations?workspace_slug=${SLUG}`)
  })

  it('connects with idempotency key header', async () => {
    bffRequestMock.mockResolvedValue({ ...CONNECTION, request_id: 'req-1' })
    const result = await connectIntegration(
      {
        workspace_slug: SLUG,
        provider: 'shopee_catalog',
        external_account_ref: 'shop-1',
        scopes: ['catalog:read'],
      },
      KEY,
    )
    expect(result.status).toBe('connected')
    const call = bffRequestMock.mock.calls[0] ?? []
    expect(call[0]).toBe('/bff/integrations/requests')
    expect((call[1] as { headers: Record<string, string> }).headers['Idempotency-Key']).toBe(KEY)
  })

  it('disconnects via path id and passes body', async () => {
    bffRequestMock.mockResolvedValue({
      ...CONNECTION,
      state: 'disconnected',
      status: 'disconnected',
      credential_revoked: true,
      request_id: 'req-2',
    })
    const result = await disconnectIntegration(SLUG, INTEGRATION_ID, { expected_version: 1 }, KEY)
    expect(result.status).toBe('disconnected')
    expect(bffRequestMock.mock.calls[0]?.[0]).toBe(
      `/bff/integrations/${INTEGRATION_ID}/disconnect`,
    )
    expect(bffRequestMock.mock.calls[0]?.[1]?.body).toMatchObject({
      workspace_slug: SLUG,
      expected_version: 1,
    })
  })

  it('rejects invalid ids before calling the bff', async () => {
    await expect(getIntegrationConnection(SLUG, 'not-a-uuid')).rejects.toThrow()
    await expect(lookupIntegrationRequest(SLUG, 'bad id!')).rejects.toThrow()
    expect(bffRequestMock).not.toHaveBeenCalled()
  })
})

describe('integrations formatters', () => {
  it('maps states and scopes to Indonesian labels', () => {
    expect(formatIntegrationState('connected')).toBe('Terhubung')
    expect(formatIntegrationState('pending')).toBe('Tertunda')
    expect(formatIntegrationState('disconnected')).toBe('Terputus')
    expect(formatScopeLabel('catalog:read')).toBe('Katalog (baca)')
    expect(formatScopeLabel('inventory:write')).toBe('Stok (tulis)')
    expect(formatConsentPurpose('optional_product_telemetry')).toBe(
      'Telemetri produk opsional',
    )
  })

  it('detects write-scope demands', () => {
    expect(
      isWriteScopeDemand({ ...CONNECTION, state: 'pending', pending_reason: 'provider_requests_write_scope' }),
    ).toBe(true)
    expect(isWriteScopeDemand(CONNECTION)).toBe(false)
  })
})
