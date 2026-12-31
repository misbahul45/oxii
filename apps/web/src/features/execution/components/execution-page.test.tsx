import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const {
  useCurrentWorkspaceMock,
  useExecuteMock,
  useRetryMock,
  executeMutateMock,
  retryMutateMock,
} = vi.hoisted(() => ({
  useCurrentWorkspaceMock: vi.fn(),
  useExecuteMock: vi.fn(),
  useRetryMock: vi.fn(),
  executeMutateMock: vi.fn(),
  retryMutateMock: vi.fn(),
}))

vi.mock('@/features/workspace/hooks/use-workspace', () => ({
  useCurrentWorkspace: useCurrentWorkspaceMock,
}))
vi.mock('../hooks/use-execution', () => ({
  useExecuteAction: useExecuteMock,
  useRetryExecution: useRetryMock,
}))

import { ExecutionPage } from './execution-page'

const ACTION_ID = '2b3c4d5e-6f7a-4b8c-9d0e-1f2a3b4c5d6e'
const EXECUTION_ID = '3c4d5e6f-7a8b-4c9d-0e1f-2a3b4c5d6e7f'

beforeEach(() => {
  useCurrentWorkspaceMock.mockReturnValue({
    data: { name: 'Toko Maju', workspace_slug: 'toko-maju' },
    isLoading: false,
    error: null,
  })
  useExecuteMock.mockReturnValue({
    mutate: executeMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
  useRetryMock.mockReturnValue({
    mutate: retryMutateMock,
    isPending: false,
    data: undefined,
    error: null,
  })
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ExecutionPage', () => {
  it('retries the current business without offering a switch', async () => {
    const refetch = vi.fn()
    useCurrentWorkspaceMock.mockReturnValue({ data: undefined, error: null, refetch })
    render(<ExecutionPage />)
    expect(screen.queryByRole('link')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Coba lagi' }))
    expect(refetch).toHaveBeenCalledOnce()
  })

  it('executes an approved action by id', async () => {
    const user = userEvent.setup()
    render(<ExecutionPage />)
    await user.type(screen.getByLabelText('ID aksi'), ACTION_ID)
    await user.click(screen.getByRole('button', { name: /jalankan eksekusi/i }))
    expect(executeMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        body: expect.objectContaining({ workspace_slug: 'toko-maju', action_id: ACTION_ID }),
        idempotencyKey: expect.any(String),
      }),
      expect.anything(),
    )
  })

  it('shows completed steps and offers retry only for a failed verification step', async () => {
    const user = userEvent.setup()
    useExecuteMock.mockReturnValue({
      mutate: executeMutateMock,
      isPending: false,
      error: null,
      data: {
        execution_id: EXECUTION_ID,
        action_id: ACTION_ID,
        status: 'completed',
        decision_id: '4d5e6f7a-8b9c-4d0e-1f2a-3b4c5d6e7f8a',
        policy_version: '3',
        result: {
          kind: 'price_change',
          product_id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d',
          from_amount: 12000,
          to_amount: 15000,
          reason: 'Menyesuaikan margin',
        },
        steps: [
          {
            step_id: '5e6f7a8b-9c0d-4e1f-2a3b-4c5d6e7f8a9b',
            name: 'apply_price_change',
            status: 'completed',
            attempts: 1,
            max_attempts: 3,
            lease_until: null,
          },
          {
            step_id: '6f7a8b9c-0d1e-4f2a-3b4c-5d6e7f8a9b0c',
            name: 'verify_price',
            status: 'failed',
            attempts: 1,
            max_attempts: 3,
            lease_until: null,
          },
        ],
      },
    })
    render(<ExecutionPage />)
    expect(screen.getByText('apply_price_change')).toBeTruthy()
    await user.click(screen.getByRole('button', { name: /coba lagi langkah gagal/i }))
    expect(retryMutateMock).toHaveBeenCalledWith(
      expect.objectContaining({
        executionId: EXECUTION_ID,
        body: expect.objectContaining({ workspace_slug: 'toko-maju' }),
        idempotencyKey: expect.any(String),
      }),
    )
  })
})
