import { afterEach, expect, it, vi } from 'vitest'
import { getLandingAction } from './landing-links'

afterEach(() => {
  vi.restoreAllMocks()
})

it.each([undefined, 'true'])('offers local registration for %s', (flag) => {
  expect(getLandingAction(false, flag)).toEqual({
    href: '/authentication',
    label: 'Get started',
    shortLabel: 'Get started',
  })
})

it.each(['false', '', 'TRUE', 'https://example.org/private'])(
  'hides unavailable registration and logs only the reason for %s',
  (flag) => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    expect(getLandingAction(false, flag)).toBeNull()
    expect(warn).toHaveBeenCalledWith(
      `OXII_LANDING_REGISTRATION_ENABLED: ${flag === 'false' ? 'disabled' : 'invalid'}`,
    )
  },
)

it.each([undefined, 'true', 'false', 'invalid'])('keeps workspace access for %s', (flag) => {
  expect(getLandingAction(true, flag)).toEqual({
    href: '/dashboard',
    label: 'Open workspace',
    shortLabel: 'Workspace',
  })
})
