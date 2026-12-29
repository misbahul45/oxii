import '@testing-library/jest-dom/vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { bffRequest } from '@/lib/api/bff-client'
import { EvidenceForm } from './evidence-form'

vi.mock('@/lib/api/bff-client', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api/bff-client')>()),
  bffRequest: vi.fn(),
}))

it('checks citation access again and clears an unavailable answer', async () => {
  vi.mocked(bffRequest)
    .mockResolvedValueOnce({
      answer: 'Lampirkan nota.',
      citations: [{ version_id: 'v1', quote: 'Lampirkan nota.' }],
    })
    .mockRejectedValueOnce(new Error('Archived'))
  render(<EvidenceForm />)
  fireEvent.change(screen.getByLabelText('Workspace'), { target: { value: 'toko' } })
  fireEvent.change(screen.getByLabelText('Pertanyaan'), { target: { value: 'Syarat retur?' } })
  fireEvent.click(screen.getByRole('button', { name: 'Tanya Copilot' }))
  expect(await screen.findByText('Lampirkan nota.')).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Buka sumber 1' }))
  expect(await screen.findByRole('alert')).toBeVisible()
  expect(screen.queryByText('Lampirkan nota.')).toBeNull()
})
