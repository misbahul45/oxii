import { z } from 'zod'

import { PASSWORD_MAX_CHARS, PASSWORD_MIN_CHARS } from '@/lib/config/app'

const emailField = z
  .string()
  .trim()
  .toLowerCase()
  .min(1, 'Email wajib diisi')
  .pipe(z.email('Masukkan alamat email yang valid'))

const newPasswordField = z
  .string()
  .min(PASSWORD_MIN_CHARS, `Sandi minimal ${PASSWORD_MIN_CHARS} karakter`)
  .max(PASSWORD_MAX_CHARS, `Sandi maksimal ${PASSWORD_MAX_CHARS} karakter`)

const passwordConfirmation = z.string().min(1, 'Ulangi sandi yang sama')

export const loginFormSchema = z.object({
  email: emailField,
  password: z.string().min(1, 'Sandi wajib diisi').max(256, 'Sandi terlalu panjang'),
})

export const registerFormSchema = z
  .object({
    email: emailField,
    password: newPasswordField,
    confirmPassword: passwordConfirmation,
  })
  .refine((values) => values.password === values.confirmPassword, {
    message: 'Sandi dan ulangannya harus sama',
    path: ['confirmPassword'],
  })

export const passwordResetRequestFormSchema = z.object({
  email: emailField,
})

export const passwordResetConfirmFormSchema = z
  .object({
    password: newPasswordField,
    confirmPassword: passwordConfirmation,
  })
  .refine((values) => values.password === values.confirmPassword, {
    message: 'Sandi dan ulangannya harus sama',
    path: ['confirmPassword'],
  })

export type LoginFormValues = z.infer<typeof loginFormSchema>
export type RegisterFormValues = z.infer<typeof registerFormSchema>
export type PasswordResetRequestFormValues = z.infer<typeof passwordResetRequestFormSchema>
export type PasswordResetConfirmFormValues = z.infer<typeof passwordResetConfirmFormSchema>
