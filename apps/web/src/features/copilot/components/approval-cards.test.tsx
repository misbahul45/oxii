import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, assert, expect, test, vi } from 'vitest'
import { ApprovalCards } from './approval-cards'
import type { Run } from '../run'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('requires explicit confirmation for the displayed proposal and does not execute it', async () => {
  const user = userEvent.setup()
  const id = crypto.randomUUID()
  const action_id = crypto.randomUUID()
  const run: Run = {
    id,
    question: 'Tampilkan usulan harga',
    conversation_id: 'c',
    created_at: 'now',
    status: 'completed',
    events: [
      {
        version: 1,
        seq: 1,
        at: 'now',
        run_id: id,
        kind: 'approval.requested',
        payload: {
          items: [
            {
              action_id,
              sku: 'Kopi',
              reason: 'Promo',
              version: 1,
              amount: 15000,
              original_amount: 18000,
            },
          ],
        },
      },
    ],
  }
  const fetch = vi
    .fn()
    .mockResolvedValue(
      Response.json({ data: { status: 'approved', proposal_version: 1, action_id } }),
    )
  vi.stubGlobal('fetch', fetch)
  render(<ApprovalCards run={run} />)
  await user.click(screen.getByText('Tinjau persetujuan'))
  expect(fetch).not.toHaveBeenCalled()
  await user.click(screen.getByText('Ya, setujui harga ini'))
  expect((await screen.findByRole('status')).textContent).toContain('Persetujuan tercatat')
  expect(fetch).toHaveBeenCalledTimes(1)
  const [request] = fetch.mock.calls
  assert.isDefined(request)
  expect(JSON.parse(request[1].body)).toEqual({ run_id: id, approve_action: action_id })
})
