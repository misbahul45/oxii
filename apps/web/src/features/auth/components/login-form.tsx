'use client'

import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useForm } from 'react-hook-form'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'

import { useLogin } from '../hooks/use-auth'
import { authStyles } from '../lib/auth-styles'
import { loginFormSchema, type LoginFormValues } from '../schemas/auth.schema'

export function LoginForm({ nextPath }: { nextPath: string }) {
  const login = useLogin(nextPath)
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
        <Input
          id="email"
          type="email"
          autoComplete="email"
          inputMode="email"
          placeholder="nama@perusahaan.id"
          className={authStyles.field}
          aria-invalid={errors.email ? 'true' : 'false'}
          aria-describedby={errors.email ? 'email-error' : undefined}
          disabled={pending}
          {...register('email')}
        />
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
        <Input
          id="password"
          type="password"
          autoComplete="current-password"
          className={authStyles.field}
          aria-invalid={errors.password ? 'true' : 'false'}
          aria-describedby={errors.password ? 'password-error' : undefined}
          disabled={pending}
          {...register('password')}
        />
        {errors.password ? (
          <p id="password-error" role="alert" className={authStyles.fieldError}>
            {errors.password.message}
          </p>
        ) : null}
      </div>

      <Button type="submit" className={authStyles.action} disabled={pending}>
        {pending ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {pending ? 'Memeriksa…' : 'Masuk'}
      </Button>
    </form>
  )
}
