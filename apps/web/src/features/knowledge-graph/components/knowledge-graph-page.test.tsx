import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { useCurrentWorkspaceMock, useLinkMock, useResolveMock, linkMutateMock, resolveMutateMock } =
  vi.hoisted(() => ({
    useCurrentWorkspaceMock: vi.fn(),
    useLinkMock: vi.fn(),
    useResolveMock: vi.fn(),
    linkMutateMock: vi.fn(),
    resolveMutateMock: vi.fn(),
  }))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-knowledge-graph', () => ({
  useLinkProduct: useLinkMock,
  useResolveEntity: useResolveMock,
}))

import { KnowledgeGraphPage } from './knowledge-graph-page'

const PRODUCT_ID = '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d'
const PRODUCT_B = '9d8c7b6a-5f4e-4d2c-8b0a-9f8e7d6c5b4a'
const VERSION_ID = '4f1c8a92-7d3b-4e21-9a08-1b2c3d4e5f60'

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  useLinkMock.mockReturnValue({
    mutate: linkMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
  useResolveMock.mockReturnValue({
    mutate: resolveMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('KnowledgeGraphPage', () => {
  it('retries the current business without offering a switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<KnowledgeGraphPage />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

  it('links a product to an active knowledge version', async () => {
    const user = userEvent.setup()
    render(<KnowledgeGraphPage />)
    await user.type(screen.getByLabelText('ID produk'), PRODUCT_ID)
    await user.type(screen.getByLabelText('ID versi pengetahuan'), VERSION_ID)
    await user.click(screen.getByRole('button', { name: /tautkan produk/i }))
    expect(linkMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          product_id: PRODUCT_ID,
          version_id: VERSION_ID,
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('resolves an ambiguous entity through explicit selection', async () => {
    const user = userEvent.setup()
    render(<KnowledgeGraphPage />)
    await user.type(screen.getByLabelText('ID versi sumber'), VERSION_ID)
    await user.type(screen.getByLabelText('ID kandidat produk'), `${PRODUCT_ID}\n${PRODUCT_B}`)
    await user.type(screen.getByLabelText('ID produk terpilih'), PRODUCT_B)
    await user.click(screen.getByRole('button', { name: /selesaikan entitas/i }))
    expect(resolveMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({
          workspace_slug: 'toko-maju',
          version_id: VERSION_ID,
          candidate_ids: [PRODUCT_ID, PRODUCT_B],
          selected_id: PRODUCT_B,
        }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })
})
