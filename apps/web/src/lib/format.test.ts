import { describe, expect, it } from 'vitest'

import { formatDurationMs, formatJobDuration, shortId, truncateText } from './format'

describe('format helpers', () => {
  it('formats durations across units', () => {
    expect(formatDurationMs(null)).toBe('—')
    expect(formatDurationMs(420)).toBe('420 ms')
    expect(formatDurationMs(1500)).toBe('1.5 s')
    expect(formatDurationMs(65_000)).toBe('1m 5s')
  })

  it('prefers backend timing when available', () => {
    expect(
      formatJobDuration({
        created_at: '2026-01-01T00:00:00Z',
        completed_at: '2026-01-01T00:00:03Z',
        timing: { duration_ms: 2500 },
      }),
    ).toBe('2.5 s')
  })

  it('falls back to timestamp difference', () => {
    expect(
      formatJobDuration({
        created_at: '2026-01-01T00:00:00Z',
        completed_at: '2026-01-01T00:00:03Z',
      }),
    ).toBe('3.0 s')
  })

  it('shortens ids and truncates long text', () => {
    expect(shortId('abcdef1234567890')).toBe('abcdef12')
    expect(truncateText('hello   world\tagain', 11)).toBe('hello world…')
  })
})
