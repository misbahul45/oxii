import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import type { Run } from '../run'
import { ConversationHistory } from './conversation-history'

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

function makeRun(overrides: Partial<Run> = {}): Run {
  return {
    id: crypto.randomUUID(),
    conversation_id: crypto.randomUUID(),
    question: 'Apa kebijakan retur?',
    created_at: new Date().toISOString(),
    status: 'completed',
    events: [],
    ...overrides,
  }
}

function makeProps(overrides: Partial<Parameters<typeof ConversationHistory>[0]> = {}) {
  return {
    runs: [],
    metadata: {},
    active: '',
    onSelect: vi.fn(),
    onChange: vi.fn().mockResolvedValue(undefined),
    ...overrides,
  }
}

async function openSheet(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole('button', { name: /riwayat/i }))
  return screen.findByRole('dialog')
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('ConversationHistory', () => {
  it('renders a trigger button with History icon and Riwayat text', () => {
    render(<ConversationHistory {...makeProps()} />)
    expect(screen.getByRole('button', { name: /riwayat/i })).toBeTruthy()
  })

  it('opens the sheet when the trigger is clicked', async () => {
    const user = userEvent.setup()
    render(<ConversationHistory {...makeProps()} />)
    const dialog = await openSheet(user)
    expect(within(dialog).getByText('Riwayat Percakapan')).toBeTruthy()
  })

  it('groups runs by conversation_id and shows the auto-title from the first question', async () => {
    const user = userEvent.setup()
    const runs = [
      makeRun({
        conversation_id: 'conv-a',
        question: 'Pertanyaan pertama A',
        created_at: '2026-01-01T10:00:00Z',
      }),
      makeRun({
        conversation_id: 'conv-a',
        question: 'Pertanyaan kedua A',
        created_at: '2026-01-01T11:00:00Z',
      }),
      makeRun({
        conversation_id: 'conv-b',
        question: 'Pertanyaan pertama B',
        created_at: '2026-01-01T09:00:00Z',
      }),
    ]
    render(<ConversationHistory {...makeProps({ runs })} />)
    const dialog = await openSheet(user)
    expect(within(dialog).getByText('Pertanyaan pertama A')).toBeTruthy()
    expect(within(dialog).getByText('Pertanyaan pertama B')).toBeTruthy()
    expect(within(dialog).queryByText('Pertanyaan kedua A')).toBeNull()
  })

  it('prefers the metadata title over the auto-title when present', async () => {
    const user = userEvent.setup()
    const convId = 'conv-1'
    const runs = [makeRun({ conversation_id: convId, question: 'Pertanyaan asli' })]
    const metadata = { [convId]: { title: 'Judul Kustom', archived: false } }
    render(<ConversationHistory {...makeProps({ runs, metadata })} />)
    const dialog = await openSheet(user)
    expect(within(dialog).getByText('Judul Kustom')).toBeTruthy()
    expect(within(dialog).queryByText('Pertanyaan asli')).toBeNull()
  })

  it('sorts newest conversation first by latest run created_at', async () => {
    const user = userEvent.setup()
    const runs = [
      makeRun({
        conversation_id: 'old',
        question: 'Percakapan lama',
        created_at: '2026-01-01T08:00:00Z',
      }),
      makeRun({
        conversation_id: 'new',
        question: 'Percakapan baru',
        created_at: '2026-01-02T08:00:00Z',
      }),
    ]
    render(<ConversationHistory {...makeProps({ runs })} />)
    const dialog = await openSheet(user)
    const list = within(dialog).getByRole('list')
    const items = within(list).getAllByRole('listitem')
    expect(items).toHaveLength(2)
    expect(items[0]).toHaveTextContent('Percakapan baru')
    expect(items[1]).toHaveTextContent('Percakapan lama')
  })

  it('omits runs with an empty conversation_id', async () => {
    const user = userEvent.setup()
    const runs = [
      makeRun({ conversation_id: '', question: 'Tanpa konversi' }),
      makeRun({ conversation_id: '  ', question: 'Juga tanpa konversi' }),
      makeRun({ conversation_id: 'valid', question: 'Percakapan valid' }),
    ]
    render(<ConversationHistory {...makeProps({ runs })} />)
    const dialog = await openSheet(user)
    expect(within(dialog).getByText('Percakapan valid')).toBeTruthy()
    expect(within(dialog).queryByText('Tanpa konversi')).toBeNull()
    expect(within(dialog).queryByText('Juga tanpa konversi')).toBeNull()
  })

  it('filters conversations by the Indonesian search input', async () => {
    const user = userEvent.setup()
    const runs = [
      makeRun({ conversation_id: 'a', question: 'Kebijakan retur barang' }),
      makeRun({ conversation_id: 'b', question: 'Simulasi harga jual' }),
    ]
    render(<ConversationHistory {...makeProps({ runs })} />)
    const dialog = await openSheet(user)
    await user.type(within(dialog).getByLabelText('Cari percakapan'), 'retur')
    expect(within(dialog).getByText('Kebijakan retur barang')).toBeTruthy()
    expect(within(dialog).queryByText('Simulasi harga jual')).toBeNull()
  })

  it('shows an empty state message when no conversations match the search', async () => {
    const user = userEvent.setup()
    const runs = [makeRun({ conversation_id: 'a', question: 'Kebijakan retur' })]
    render(<ConversationHistory {...makeProps({ runs })} />)
    const dialog = await openSheet(user)
    await user.type(within(dialog).getByLabelText('Cari percakapan'), 'xyz')
    expect(within(dialog).getByText('Tidak ada percakapan yang cocok.')).toBeTruthy()
  })

  it('shows an empty state when there are no conversations at all', async () => {
    const user = userEvent.setup()
    render(<ConversationHistory {...makeProps()} />)
    const dialog = await openSheet(user)
    expect(within(dialog).getByText('Belum ada riwayat percakapan.')).toBeTruthy()
  })

  it('highlights the active conversation with aria-current', async () => {
    const user = userEvent.setup()
    const runs = [
      makeRun({ conversation_id: 'active-conv', question: 'Percakapan aktif' }),
      makeRun({ conversation_id: 'other-conv', question: 'Percakapan lain' }),
    ]
    render(<ConversationHistory {...makeProps({ runs, active: 'active-conv' })} />)
    const dialog = await openSheet(user)
    const activeButton = within(dialog).getByText('Percakapan aktif').closest('button')
    expect(activeButton).toHaveAttribute('aria-current', 'true')
    const otherButton = within(dialog).getByText('Percakapan lain').closest('button')
    expect(otherButton).not.toHaveAttribute('aria-current')
  })

  it('calls onSelect with the conversation_id when a conversation is clicked', async () => {
    const user = userEvent.setup()
    const onSelect = vi.fn()
    const runs = [makeRun({ conversation_id: 'conv-42', question: 'Pilih saya' })]
    render(<ConversationHistory {...makeProps({ runs, onSelect })} />)
    const dialog = await openSheet(user)
    const button = within(dialog).getByText('Pilih saya').closest('button')
    expect(button).not.toBeNull()
    await user.click(button as HTMLButtonElement)
    expect(onSelect).toHaveBeenCalledWith('conv-42')
  })

  it('renames a conversation through the dialog and calls onChange', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn().mockResolvedValue(undefined)
    const convId = 'conv-rename'
    const runs = [makeRun({ conversation_id: convId, question: 'Judul lama' })]
    render(<ConversationHistory {...makeProps({ runs, onChange })} />)
    const dialog = await openSheet(user)
    await user.click(within(dialog).getByRole('button', { name: /opsi untuk judul lama/i }))
    await user.click(await screen.findByRole('menuitem', { name: /ganti nama/i }))
    const renameDialog = await screen.findByRole('dialog', { name: /ganti nama percakapan/i })
    const input = within(renameDialog).getByLabelText('Judul percakapan')
    await user.clear(input)
    await user.type(input, 'Judul baru')
    await user.click(within(renameDialog).getByRole('button', { name: /simpan/i }))
    expect(onChange).toHaveBeenCalledWith(convId, 'Judul baru', false)
  })

  it('archives a conversation via the dropdown and calls onChange', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn().mockResolvedValue(undefined)
    const convId = 'conv-archive'
    const runs = [makeRun({ conversation_id: convId, question: 'Arsipkan saya' })]
    render(<ConversationHistory {...makeProps({ runs, onChange })} />)
    const dialog = await openSheet(user)
    await user.click(within(dialog).getByRole('button', { name: /opsi untuk arsipkan saya/i }))
    await user.click(await screen.findByRole('menuitem', { name: /arsipkan/i }))
    expect(onChange).toHaveBeenCalledWith(convId, 'Arsipkan saya', true)
  })

  it('restores an archived conversation via the dropdown and calls onChange', async () => {
    const user = userEvent.setup()
    const onChange = vi.fn().mockResolvedValue(undefined)
    const convId = 'conv-restore'
    const runs = [makeRun({ conversation_id: convId, question: 'Pulihkan saya' })]
    const metadata = { [convId]: { title: 'Pulihkan saya', archived: true } }
    render(<ConversationHistory {...makeProps({ runs, metadata, onChange })} />)
    const dialog = await openSheet(user)
    await user.click(within(dialog).getByRole('button', { name: /opsi untuk pulihkan saya/i }))
    await user.click(await screen.findByRole('menuitem', { name: /pulihkan/i }))
    expect(onChange).toHaveBeenCalledWith(convId, 'Pulihkan saya', false)
  })

  it('shows a Diarsipkan badge on archived conversations', async () => {
    const user = userEvent.setup()
    const convId = 'conv-archived'
    const runs = [makeRun({ conversation_id: convId, question: 'Sudah diarsipkan' })]
    const metadata = { [convId]: { title: 'Sudah diarsipkan', archived: true } }
    render(<ConversationHistory {...makeProps({ runs, metadata })} />)
    const dialog = await openSheet(user)
    expect(within(dialog).getByText('Diarsipkan')).toBeTruthy()
  })
})
