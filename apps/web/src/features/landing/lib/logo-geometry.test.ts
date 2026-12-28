import { describe, expect, it } from 'vitest'
import { measureLogoJourney, positionLogo } from './logo-geometry'

const source = { left: 400, top: 150, width: 600, height: 162 }
const target = { left: 56, top: 20, width: 112, height: 30.24 }

describe('the shared logo journey', () => {
  it('aligns the exact source and destination with proportional scaling', () => {
    const journey = measureLogoJourney(source, target)
    expect(journey).not.toBeNull()
    if (!journey) return

    expect(positionLogo(journey, 0)).toEqual({ x: 400, y: 150, scale: 1 })
    expect(positionLogo(journey, 1)).toEqual({ x: 56, y: 20, scale: 112 / 600 })
    expect(positionLogo(journey, 0.5)).toEqual({
      x: 228,
      y: 85,
      scale: (600 + 112) / 2 / 600,
    })
  })

  it('reuses the same geometry on reversal and clamps out-of-range progress', () => {
    const journey = measureLogoJourney(source, target)
    expect(journey).not.toBeNull()
    if (!journey) return

    const mid = positionLogo(journey, 0.62)
    expect(positionLogo(journey, 2)).toEqual(positionLogo(journey, 1))
    expect(positionLogo(journey, 0.62)).toEqual(mid)
    expect(positionLogo(journey, -1)).toEqual(positionLogo(journey, 0))
  })

  it('accepts remeasured mobile positions and rejects missing or invalid geometry', () => {
    const mobile = measureLogoJourney({ ...source, left: 42, width: 276 }, target)
    expect(mobile).not.toBeNull()
    if (!mobile) return

    expect(positionLogo(mobile, 1).scale).toBe(112 / 276)
    expect(measureLogoJourney(null, target)).toBeNull()
    expect(measureLogoJourney({ ...source, width: 0 }, target)).toBeNull()
    expect(measureLogoJourney(source, { ...target, left: Number.NaN })).toBeNull()
  })
})
