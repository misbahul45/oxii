import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import type { ComponentProps } from 'react'
import { MessageFeedback } from './message-feedback'

beforeAll(() => {
  if (!Element.prototype.hasPointerCapture) {
    Element.prototype.hasPointerCapture = () => false
  }
  if (!Element.prototype.setPointerCapture) {
    Element.prototype.setPointerCapture = () => {}
  }
  if (!Element.prototype.releasePointerCapture) {
    Element.prototype.releasePointerCapture = () => {}
  }
  if (!Element.prototype.scrollIntoView) {
    Element.prototype.scrollIntoView = () => {}
  }
  if (!globalThis.ResizeObserver) {
    globalThis.ResizeObserver = class ResizeObserver {
      observe() {}
      unobserve() {}
      disconnect() {}
    }
  }
})

type Value = { rating: 'up' | 'down'; reason: string; comment: string }
type Props = ComponentProps<typeof MessageFeedback>

function deferred() {
  let resolve!: () => void
  let reject!: (error: Error) => void
  const promise = new Promise<void>((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

function renderFeedback(overrides: Partial<Props> = {}) {
  const props: Props = {
    save: vi.fn().mockResolvedValue(undefined),
    revise: vi.fn(),
    ...overrides,
  }
  render(<MessageFeedback {...props} />)
  return props
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('MessageFeedback', () => {
  it('exposes compact accessible rating controls with tooltips', () => {
    renderFeedback()

    const up = screen.getByRole('button', { name: 'Membantu' })
    const down = screen.getByRole('button', { name: 'Kurang membantu' })
    expect(up).toHaveAttribute('aria-pressed', 'false')
    expect(down).toHaveAttribute('aria-pressed', 'false')
    expect(up).toHaveAttribute('title', 'Membantu')
    expect(down).toHaveAttribute('title', 'Kurang membantu')
    expect(screen.queryByRole('button', { name: 'Perbaiki jawaban' })).toBeNull()
  })

  it('saves a positive rating optimistically and offers revision after confirmation', async () => {
    const user = userEvent.setup()
    const pending = deferred()
    const save = vi.fn().mockReturnValue(pending.promise)
    const revise = vi.fn()
    renderFeedback({ save, revise })

    const up = screen.getByRole('button', { name: 'Membantu' })
    await user.click(up)

    expect(up).toHaveAttribute('aria-pressed', 'true')
    expect(save).toHaveBeenCalledWith({ rating: 'up', reason: '', comment: '' })
    expect(screen.queryByRole('button', { name: 'Perbaiki jawaban' })).toBeNull()

    pending.resolve()
    const reviseButton = await screen.findByRole('button', { name: 'Perbaiki jawaban' })
    await user.click(reviseButton)
    expect(revise).toHaveBeenCalledTimes(1)
  })

  it('collects optional negative details and enforces the comment limit', async () => {
    const user = userEvent.setup()
    const save = vi.fn().mockResolvedValue(undefined)
    renderFeedback({ save })

    await user.click(screen.getByRole('button', { name: 'Kurang membantu' }))
    expect(save).not.toHaveBeenCalled()
    const reason = screen.getByLabelText('Alasan (opsional)')
    for (const label of [
      'Perhitungan salah',
      'Data tidak akurat',
      'Terlalu panjang',
      'Kurang detail',
      'Lainnya',
    ]) {
      expect(screen.getByRole('option', { name: label })).toBeTruthy()
    }
    await user.selectOptions(reason, 'Data tidak akurat')
    const comment = screen.getByLabelText('Komentar (opsional)')
    fireEvent.change(comment, { target: { value: 'x'.repeat(1001) } })
    expect(comment).toHaveValue('x'.repeat(1000))
    fireEvent.change(comment, { target: { value: 'Perlu contoh perhitungan' } })
    await user.click(screen.getByRole('button', { name: 'Kirim masukan' }))

    expect(save).toHaveBeenCalledWith({
      rating: 'down',
      reason: 'Data tidak akurat',
      comment: 'Perlu contoh perhitungan',
    })
    expect(await screen.findByRole('button', { name: 'Perbaiki jawaban' })).toBeTruthy()
  })

  it('rolls back a failed optimistic save and retries the same value', async () => {
    const user = userEvent.setup()
    const save = vi
      .fn()
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce(undefined)
    renderFeedback({ save })

    const up = screen.getByRole('button', { name: 'Membantu' })
    await user.click(up)
    expect(await screen.findByRole('alert')).toHaveTextContent('Masukan belum disimpan')
    expect(up).toHaveAttribute('aria-pressed', 'false')

    await user.click(screen.getByRole('button', { name: 'Coba lagi' }))
    await waitFor(() => expect(up).toHaveAttribute('aria-pressed', 'true'))
    expect(save).toHaveBeenNthCalledWith(2, { rating: 'up', reason: '', comment: '' })
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('toggles saved feedback off and cancels an unsaved negative draft', async () => {
    const user = userEvent.setup()
    const initial: Value = { rating: 'up', reason: '', comment: '' }
    const save = vi.fn().mockResolvedValue(undefined)
    const { unmount } = render(<MessageFeedback initial={initial} save={save} revise={vi.fn()} />)

    const up = screen.getByRole('button', { name: 'Membantu' })
    await user.click(up)
    expect(save).toHaveBeenCalledWith(null)
    await waitFor(() => expect(up).toHaveAttribute('aria-pressed', 'false'))
    unmount()

    const draftSave = vi.fn().mockResolvedValue(undefined)
    renderFeedback({ save: draftSave })
    await user.click(screen.getByRole('button', { name: 'Kurang membantu' }))
    await user.selectOptions(screen.getByLabelText('Alasan (opsional)'), 'Lainnya')
    await user.click(screen.getByRole('button', { name: 'Batal' }))
    expect(screen.queryByRole('button', { name: 'Kirim masukan' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Kurang membantu' })).toHaveAttribute(
      'aria-pressed',
      'false',
    )
    expect(draftSave).not.toHaveBeenCalled()
  })
})
