import { describe, expect, it } from 'vitest'

import {
  loginFormSchema,
  passwordResetConfirmFormSchema,
  passwordResetRequestFormSchema,
  registerFormSchema,
} from './auth.schema'

const PASSWORD = 'sandi-panjang-123'

describe('authentication form schemas', () => {
  it('requires a valid email for sign in', () => {
    expect(loginFormSchema.safeParse({ email: 'bukan-email', password: PASSWORD }).success).toBe(
      false,
    )
    expect(
      loginFormSchema.safeParse({ email: ' demo@oxii.local ', password: PASSWORD }).success,
    ).toBe(true)
  })

  it('holds registration passwords between 12 and 128 characters', () => {
    const parse = (password: string) =>
      registerFormSchema.safeParse({
        email: 'demo@oxii.local',
        password,
        confirmPassword: password,
      })

    expect(parse('a'.repeat(11)).success).toBe(false)
    expect(parse('a'.repeat(12)).success).toBe(true)
    expect(parse('a'.repeat(128)).success).toBe(true)
    expect(parse('a'.repeat(129)).success).toBe(false)
  })

  it('reports a mismatched confirmation on the confirmation field', () => {
    const result = registerFormSchema.safeParse({
      email: 'demo@oxii.local',
      password: PASSWORD,
      confirmPassword: `${PASSWORD}x`,
    })

    expect(result.success).toBe(false)
    expect(result.error?.issues.map((issue) => issue.path.join('.'))).toContain('confirmPassword')
  })

  it('normalizes the email used for a password reset request', () => {
    const result = passwordResetRequestFormSchema.safeParse({ email: ' Demo@OXII.local ' })

    expect(result.success).toBe(true)
    expect(result.data?.email).toBe('demo@oxii.local')
  })

  it('requires a matching password pair for a reset confirmation', () => {
    const valid = passwordResetConfirmFormSchema.safeParse({
      password: PASSWORD,
      confirmPassword: PASSWORD,
    })
    const mismatched = passwordResetConfirmFormSchema.safeParse({
      password: PASSWORD,
      confirmPassword: 'lain-lagi-123',
    })

    expect(valid.success).toBe(true)
    expect(mismatched.success).toBe(false)
  })
})
