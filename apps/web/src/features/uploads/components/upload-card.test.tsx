import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./upload-api', () => ({ uploadFile: vi.fn() }))

import { uploadFile } from './upload-api'
import { MAX_UPLOAD_BYTES } from './upload-policy'

import { UploadCard } from './upload-card'

const URL_SIGNED = 'https://storage.oxii.local/uploads/nota.pdf?signature=abc123'

function fileOf(bytes: number, name = 'nota.pdf') {
  return new File([new Uint8Array(bytes)], name, { type: 'application/pdf' })
}

function uploadResult() {
  return { key: 'uploads/nota.pdf', name: 'nota.pdf', size: 2048, url: URL_SIGNED }
}

function deferred() {
  let resolve: (value: ReturnType<typeof uploadResult>) => void = () => {}
  let reject: (error: Error) => void = () => {}
  const promise = new Promise<ReturnType<typeof uploadResult>>((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

function submitButton() {
  return screen.getByRole('button', { name: /unggah berkas|mengunggah/i }) as HTMLButtonElement
}

beforeEach(() => {
  vi.mocked(uploadFile).mockReset()
  vi.mocked(uploadFile).mockResolvedValue(uploadResult())
})

afterEach(() => {
  cleanup()
})

describe('UploadCard', () => {
  it('describes the accepted file in Indonesian', () => {
    render(<UploadCard />)

    expect(screen.getByRole('heading', { name: 'Unggah berkas' })).toBeTruthy()
    expect(screen.getByText(/satu berkas apa pun, maksimal 4 MiB/i)).toBeTruthy()
    expect(screen.getByLabelText('Berkas')).toBeTruthy()
    expect(screen.getByText(/tautan unduh bersifat sementara/i)).toBeTruthy()
  })

  it('keeps the submit button disabled until a file is chosen', async () => {
    const user = userEvent.setup()
    render(<UploadCard />)

    expect(submitButton().disabled).toBe(true)

    await user.upload(screen.getByLabelText('Berkas'), fileOf(2048))

    expect(submitButton().disabled).toBe(false)
    expect(screen.getByText(/nota\.pdf · 2\.0 KB/)).toBeTruthy()
  })

  it('rejects an oversized file as soon as it is chosen, without calling the API', async () => {
    const user = userEvent.setup()
    render(<UploadCard />)

    await user.upload(screen.getByLabelText('Berkas'), fileOf(MAX_UPLOAD_BYTES + 1))

    expect((await screen.findByRole('alert')).textContent).toMatch(/melebihi batas/i)
    expect(submitButton().disabled).toBe(true)
    expect(uploadFile).not.toHaveBeenCalled()
  })

  it('uploads once and shows the signed download link', async () => {
    const user = userEvent.setup()
    render(<UploadCard />)

    await user.upload(screen.getByLabelText('Berkas'), fileOf(2048))
    await user.click(submitButton())

    expect(await screen.findByText('Berhasil diunggah')).toBeTruthy()
    expect(uploadFile).toHaveBeenCalledTimes(1)
    expect(uploadFile).toHaveBeenCalledWith(expect.any(File), expect.anything())

    const link = screen.getByRole('link', { name: /unduh berkas/i })
    expect(link.getAttribute('href')).toBe(URL_SIGNED)
    expect(link.getAttribute('target')).toBe('_blank')
    expect(link.getAttribute('rel')).toBe('noopener noreferrer')
    expect((screen.getByLabelText('Berkas') as HTMLInputElement).value).toBe('')
  })

  it('shows progress and refuses a second submission while uploading', async () => {
    const user = userEvent.setup()
    const pending = deferred()
    vi.mocked(uploadFile).mockReturnValue(pending.promise)
    render(<UploadCard />)

    await user.upload(screen.getByLabelText('Berkas'), fileOf(2048))
    await user.click(submitButton())

    expect(screen.getByRole('button', { name: /mengunggah/i })).toBeTruthy()
    expect(submitButton().disabled).toBe(true)
    await user.click(submitButton())
    expect(uploadFile).toHaveBeenCalledTimes(1)

    pending.resolve(uploadResult())
    expect(await screen.findByText('Berhasil diunggah')).toBeTruthy()
  })

  it('shows the server message and allows another attempt', async () => {
    const user = userEvent.setup()
    vi.mocked(uploadFile).mockRejectedValue(
      new Error('Berkas ditolak. Periksa berkas lalu coba lagi.'),
    )
    render(<UploadCard />)

    await user.upload(screen.getByLabelText('Berkas'), fileOf(2048))
    await user.click(submitButton())

    expect((await screen.findByRole('alert')).textContent).toMatch(/berkas ditolak/i)
    expect(submitButton().disabled).toBe(false)
    expect(screen.queryByText('Berhasil diunggah')).toBeNull()
  })

  it('clears the previous result when another file is chosen', async () => {
    const user = userEvent.setup()
    render(<UploadCard />)

    await user.upload(screen.getByLabelText('Berkas'), fileOf(2048))
    await user.click(submitButton())
    await screen.findByText('Berhasil diunggah')

    await user.upload(screen.getByLabelText('Berkas'), fileOf(1024, 'lain.csv'))

    expect(screen.queryByText('Berhasil diunggah')).toBeNull()
    expect(screen.getByText(/lain\.csv · 1\.0 KB/)).toBeTruthy()
  })
})
