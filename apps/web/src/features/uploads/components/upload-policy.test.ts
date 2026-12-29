import { describe, expect, it } from 'vitest'

import { checkUpload, formatFileSize, MAX_UPLOAD_BYTES } from './upload-policy'

function fileOf(bytes: number, name = 'berkas.txt') {
  return new File([new Uint8Array(bytes)], name, { type: 'text/plain' })
}

describe('checkUpload', () => {
  it('accepts one nonempty file within the limit', () => {
    expect(checkUpload(fileOf(2048))).toEqual({ ok: true })
    expect(checkUpload(fileOf(MAX_UPLOAD_BYTES))).toEqual({ ok: true })
  })

  it('asks for a file when nothing is chosen', () => {
    expect(checkUpload(null)).toEqual({
      ok: false,
      message: 'Pilih satu berkas terlebih dahulu.',
    })
  })

  it('rejects an empty file', () => {
    expect(checkUpload(fileOf(0))).toEqual({
      ok: false,
      message: 'Berkas kosong. Pilih berkas yang memiliki isi.',
    })
  })

  it('rejects a file over four mebibytes and names the size', () => {
    const result = checkUpload(fileOf(MAX_UPLOAD_BYTES + 1, 'besar.pdf'))

    expect(result.ok).toBe(false)
    expect(result.ok === false && result.message).toMatch(/4\.0 MB/)
    expect(result.ok === false && result.message).toMatch(/melebihi batas/i)
  })
})

describe('formatFileSize', () => {
  it('formats bytes, kibibytes and mebibytes', () => {
    expect(formatFileSize(512)).toBe('512 B')
    expect(formatFileSize(2048)).toBe('2.0 KB')
    expect(formatFileSize(MAX_UPLOAD_BYTES)).toBe('4.0 MB')
  })
})
