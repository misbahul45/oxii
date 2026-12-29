'use client'

import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, Loader2, MailCheck } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'

import { useRegister } from '../hooks/use-auth'
import { useIdempotencyKeys } from '../hooks/use-idempotency-keys'
import { authStyles } from '../lib/auth-styles'
import { registerFormSchema, type RegisterFormValues } from '../schemas/auth.schema'

export function RegisterForm() {
  const registration = useRegister()
  const keys = useIdempotencyKeys()
  const [pendingEmail, setPendingEmail] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerFormSchema),
    defaultValues: { email: '', password: '', confirmPassword: '' },
    mode: 'onSubmit',
  })

  const pending = isSubmitting || registration.isPending

  if (pendingEmail) {
    return (
      <div className="space-y-4">
        <div className={authStyles.successNotice}>
          <p className="flex items-center gap-2 font-medium text-foreground">
            <MailCheck aria-hidden="true" className="size-4 text-success" />
            Akun menunggu verifikasi email
          </p>
          <p className="mt-2">
            Tautan verifikasi dikirim ke{' '}
            <span className="font-medium text-foreground">{pendingEmail}</span>. Akun aktif setelah
            tautan itu dibuka.
          </p>
        </div>

        <p className={authStyles.helper}>
          Bila alamat ini sudah pernah terdaftar, tidak ada akun baru yang dibuat. Masuk dengan
          sandi sebelumnya, atau atur ulang sandi lewat email yang sama.
        </p>
      </div>
    )
  }

  return (
    <form
      noValidate
      aria-label="Buat akun OXII"
      className="space-y-5"
      onSubmit={handleSubmit((values) => {
        const idempotencyKey = keys.keyFor(`${values.email}\u0000${values.password}`)
        registration.mutate(
          { values: { email: values.email, password: values.password }, idempotencyKey },
          {
            onSuccess: () => {
              keys.clear()
              setPendingEmail(values.email)
            },
          },
        )
      })}
    >
      {registration.isError ? (
        <Alert variant="destructive">
          <AlertCircle aria-hidden="true" />
          <AlertDescription>
            {registration.error instanceof Error
              ? registration.error.message
              : 'Pendaftaran gagal. Coba lagi.'}
          </AlertDescription>
        </Alert>
      ) : null}

      <div className="space-y-2">
        <Label htmlFor="register-email">Email</Label>
        <Input
          id="register-email"
          type="email"
          autoComplete="email"
          inputMode="email"
          placeholder="nama@perusahaan.id"
          className={authStyles.field}
          aria-invalid={errors.email ? 'true' : 'false'}
          aria-describedby={errors.email ? 'register-email-error' : undefined}
          disabled={pending}
          {...register('email')}
        />
        {errors.email ? (
          <p id="register-email-error" role="alert" className={authStyles.fieldError}>
            {errors.email.message}
          </p>
        ) : null}
      </div>

      <div className="space-y-2">
        <Label htmlFor="register-password">Sandi</Label>
        <Input
          id="register-password"
          type="password"
          autoComplete="new-password"
          className={authStyles.field}
          aria-invalid={errors.password ? 'true' : 'false'}
          aria-describedby="register-password-help"
          disabled={pending}
          {...register('password')}
        />
        {errors.password ? (
          <p role="alert" className={authStyles.fieldError}>
            {errors.password.message}
          </p>
        ) : null}
        <p id="register-password-help" className={authStyles.helper}>
          Minimal 12 karakter, maksimal 128 karakter.
        </p>
      </div>

      <div className="space-y-2">
        <Label htmlFor="register-password-confirmation">Ulangi sandi</Label>
        <Input
          id="register-password-confirmation"
          type="password"
          autoComplete="new-password"
          className={authStyles.field}
          aria-invalid={errors.confirmPassword ? 'true' : 'false'}
          aria-describedby={errors.confirmPassword ? 'register-confirm-error' : undefined}
          disabled={pending}
          {...register('confirmPassword')}
        />
        {errors.confirmPassword ? (
          <p id="register-confirm-error" role="alert" className={authStyles.fieldError}>
            {errors.confirmPassword.message}
          </p>
        ) : null}
      </div>

      <Button type="submit" className={cn(authStyles.action)} disabled={pending}>
        {pending ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {pending ? 'Mendaftarkan…' : 'Buat akun'}
      </Button>
    </form>
  )
}
