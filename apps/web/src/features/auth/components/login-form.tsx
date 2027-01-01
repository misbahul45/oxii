'use client'

import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, Eye, EyeOff, LockKeyhole, Mail, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'
import { useForm } from 'react-hook-form'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { useHydrated } from '@/hooks/use-hydrated'
import { cn } from '@/lib/utils'

import { useLogin } from '../hooks/use-auth'
import { authStyles } from '../lib/auth-styles'
import { loginFormSchema, type LoginFormValues } from '../schemas/auth.schema'

export function LoginForm({ nextPath }: { nextPath: string }) {
  const login = useLogin(nextPath)
  const hydrated = useHydrated()
  const [showPassword, setShowPassword] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginFormSchema),
    defaultValues: { email: '', password: '' },
    mode: 'onSubmit',
  })

  const pending = isSubmitting || login.isPending

  return (
    <form
      method="post"
      noValidate
      onSubmit={handleSubmit((values) => login.mutate(values))}
      className="space-y-5"
      aria-label="Masuk ke OXII"
    >
      {login.isError ? (
        <Alert variant="destructive">
          <AlertCircle aria-hidden="true" />
          <AlertDescription>
            {login.error instanceof Error ? login.error.message : 'Masuk gagal. Coba lagi.'}
          </AlertDescription>
        </Alert>
      ) : null}

      <div className="space-y-2">
        <Label htmlFor="email">Email</Label>
        <div className="relative">
          <Mail
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-muted-foreground"
          />
          <Input
            id="email"
            type="email"
            autoComplete="email"
            inputMode="email"
            placeholder="nama@perusahaan.id"
            className={cn(authStyles.field, 'pl-11')}
            aria-invalid={errors.email ? 'true' : 'false'}
            aria-describedby={errors.email ? 'email-error' : undefined}
            disabled={!hydrated || pending}
            {...register('email')}
          />
        </div>
        {errors.email ? (
          <p id="email-error" role="alert" className={authStyles.fieldError}>
            {errors.email.message}
          </p>
        ) : null}
      </div>

      <div className="space-y-2">
        <div className="flex items-baseline justify-between gap-3">
          <Label htmlFor="password">Sandi</Label>
          <Link
            href="/authentication/lupa-kata-sandi"
            className={cn('text-xs', authStyles.inlineLink)}
          >
            Lupa sandi?
          </Link>
        </div>

        <div className="relative">
          <LockKeyhole
            aria-hidden="true"
            className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-muted-foreground"
          />
          <Input
            id="password"
            type={showPassword ? 'text' : 'password'}
            autoComplete="current-password"
            placeholder="Masukkan sandi Anda"
            className={cn(authStyles.field, 'pr-10 pl-11')}
            aria-invalid={errors.password ? 'true' : 'false'}
            aria-describedby={errors.password ? 'password-error' : undefined}
            disabled={!hydrated || pending}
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
          <p id="password-error" role="alert" className={authStyles.fieldError}>
            {errors.password.message}
          </p>
        ) : null}
      </div>

      <Button type="submit" className={authStyles.action} disabled={!hydrated || pending}>
        {pending ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {pending ? 'Memeriksa…' : 'Masuk'}
      </Button>
    </form>
  )
}
