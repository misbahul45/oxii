'use client'

import { zodResolver } from '@hookform/resolvers/zod'
import {
  AlertCircle,
  CircleCheck,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  Loader2,
  MailCheck,
} from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'
import { useForm } from 'react-hook-form'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useHydrated } from '@/hooks/use-hydrated'
import { cn } from '@/lib/utils'

import { useRegister } from '../hooks/use-auth'
import { useIdempotencyKeys } from '../hooks/use-idempotency-keys'
import { authStyles } from '../lib/auth-styles'
import type { RegistrationStatus } from '../api/auth.api'
import { registerFormSchema, type RegisterFormValues } from '../schemas/auth.schema'

type SettledRegistration = {
  email: string
  status: RegistrationStatus
}

export function RegisterForm() {
  const hydrated = useHydrated()
  const registration = useRegister()
  const keys = useIdempotencyKeys()
  const [settled, setSettled] = useState<SettledRegistration | null>(null)
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)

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

  if (settled?.status === 'registration_accepted') {
    return (
      <div className="space-y-4">
        <div className={authStyles.successNotice}>
          <p className="flex items-center gap-2 font-medium text-foreground">
            <CircleCheck aria-hidden="true" className="size-4 text-success" />
            Pendaftaran diterima
          </p>
          <p className="mt-2">
            Untuk akun baru, langsung masuk dengan{' '}
            <span className="font-medium text-foreground">{settled.email}</span> dan sandi yang baru
            dibuat.
          </p>
        </div>

        <Button asChild className={authStyles.action}>
          <Link href="/login">Masuk sekarang</Link>
        </Button>

        <p className={authStyles.helper}>
          Bila alamat ini sudah pernah terdaftar, tidak ada akun baru yang dibuat. Masuk dengan
          sandi sebelumnya.
        </p>
      </div>
    )
  }

  if (settled) {
    return (
      <div className="space-y-4">
        <div className={authStyles.successNotice}>
          <p className="flex items-center gap-2 font-medium text-foreground">
            <MailCheck aria-hidden="true" className="size-4 text-success" />
            Akun menunggu verifikasi email
          </p>
          <p className="mt-2">
            Tautan verifikasi dikirim ke{' '}
            <span className="font-medium text-foreground">{settled.email}</span>. Akun aktif setelah
            tautan itu dibuka.
          </p>
        </div>

        <p className={authStyles.helper}>
          Bila alamat ini sudah pernah terdaftar, tidak ada akun baru yang dibuat. Masuk dengan
          sandi sebelumnya.
        </p>
      </div>
    )
  }

  return (
    <form
      method="post"
      noValidate
      aria-label="Buat akun OXII"
      className="space-y-5"
      onSubmit={handleSubmit((values) => {
        const idempotencyKey = keys.keyFor(`${values.email}\u0000${values.password}`)
        registration.mutate(
          { values: { email: values.email, password: values.password }, idempotencyKey },
          {
            onSuccess: (status) => {
              keys.clear()
              setSettled({ email: values.email, status })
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
        <div className="relative">
          <Mail
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-muted-foreground"
          />
          <Input
            id="register-email"
            type="email"
            autoComplete="email"
            inputMode="email"
            placeholder="nama@perusahaan.id"
            className={cn(authStyles.field, 'pl-11')}
            aria-invalid={errors.email ? 'true' : 'false'}
            aria-describedby={errors.email ? 'register-email-error' : undefined}
            disabled={pending}
            {...register('email')}
          />
        </div>
        {errors.email ? (
          <p id="register-email-error" role="alert" className={authStyles.fieldError}>
            {errors.email.message}
          </p>
        ) : null}
      </div>

      <div className="space-y-2">
        <Label htmlFor="register-password">Sandi</Label>
        <div className="relative">
          <LockKeyhole
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-muted-foreground"
          />
          <Input
            id="register-password"
            type={showPassword ? 'text' : 'password'}
            autoComplete="new-password"
            placeholder="Buat sandi yang kuat"
            className={cn(authStyles.field, 'pr-10 pl-11')}
            aria-invalid={errors.password ? 'true' : 'false'}
            aria-describedby="register-password-help"
            disabled={pending}
            {...register('password')}
          />
          <button
            type="button"
            onClick={() => setShowPassword((current) => !current)}
            className="absolute inset-y-0 right-3 flex items-center text-muted-foreground transition-colors hover:text-foreground"
            aria-label={showPassword ? 'Sembunyikan sandi' : 'Tampilkan sandi'}
            aria-pressed={showPassword}
            disabled={pending}
          >
            {showPassword ? (
              <EyeOff className="size-4" aria-hidden="true" />
            ) : (
              <Eye className="size-4" aria-hidden="true" />
            )}
          </button>
        </div>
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
        <div className="relative">
          <LockKeyhole
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-muted-foreground"
          />
          <Input
            id="register-password-confirmation"
            type={showConfirmPassword ? 'text' : 'password'}
            autoComplete="new-password"
            placeholder="Ulangi sandi"
            className={cn(authStyles.field, 'pr-10 pl-11')}
            aria-invalid={errors.confirmPassword ? 'true' : 'false'}
            aria-describedby={errors.confirmPassword ? 'register-confirm-error' : undefined}
            disabled={pending}
            {...register('confirmPassword')}
          />
          <button
            type="button"
            onClick={() => setShowConfirmPassword((current) => !current)}
            className="absolute inset-y-0 right-3 flex items-center text-muted-foreground transition-colors hover:text-foreground"
            aria-label={showConfirmPassword ? 'Sembunyikan sandi' : 'Tampilkan sandi'}
            aria-pressed={showConfirmPassword}
            disabled={pending}
          >
            {showConfirmPassword ? (
              <EyeOff className="size-4" aria-hidden="true" />
            ) : (
              <Eye className="size-4" aria-hidden="true" />
            )}
          </button>
        </div>
        {errors.confirmPassword ? (
          <p id="register-confirm-error" role="alert" className={authStyles.fieldError}>
            {errors.confirmPassword.message}
          </p>
        ) : null}
      </div>

      <Button type="submit" className={authStyles.action} disabled={!hydrated || pending}>
        {pending ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {pending ? 'Mendaftarkan…' : 'Buat akun'}
      </Button>
    </form>
  )
}
