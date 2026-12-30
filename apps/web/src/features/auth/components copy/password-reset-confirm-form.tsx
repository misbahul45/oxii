'use client'

import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, CheckCircle2, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useForm } from 'react-hook-form'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'

import { useConfirmPasswordReset } from '../hooks/use-auth'
import { useIdempotencyKeys } from '../hooks/use-idempotency-keys'
import { useTokenFragment } from '../hooks/use-token-fragment'
import { authStyles } from '../lib/auth-styles'
import {
  passwordResetConfirmFormSchema,
  type PasswordResetConfirmFormValues,
} from '../schemas/auth.schema'
import { TokenUnavailableNotice } from './token-unavailable-notice'

export function PasswordResetConfirmForm() {
  const fragment = useTokenFragment()
  const reset = useConfirmPasswordReset()
  const keys = useIdempotencyKeys()
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<PasswordResetConfirmFormValues>({
    resolver: zodResolver(passwordResetConfirmFormSchema),
    defaultValues: { password: '', confirmPassword: '' },
    mode: 'onSubmit',
  })

  if (fragment.kind !== 'token') {
    return (
      <TokenUnavailableNotice
        kind={fragment.kind}
        recoveryHref="/authentication/lupa-kata-sandi"
        recoveryLabel="Minta tautan baru"
      />
    )
  }

  if (reset.isSuccess) {
    return (
      <div className="space-y-5">
        <div className={authStyles.successNotice}>
          <p className="flex items-center gap-2 font-medium text-foreground">
            <CheckCircle2 aria-hidden="true" className="size-4 text-success" />
            Sandi baru diterima
          </p>
          <p className="mt-2">
            Masuk dengan sandi itu untuk memastikan akun bisa dipakai. Bila masuk gagal, minta
            tautan pengaturan baru karena token ini sudah terpakai.
          </p>
        </div>

        <Button asChild className={cn(authStyles.action, 'px-5')}>
          <Link href="/login">Masuk dengan sandi baru</Link>
        </Button>
      </div>
    )
  }

  const pending = isSubmitting || reset.isPending

  return (
    <form
      noValidate
      aria-label="Simpan sandi baru"
      className="space-y-5"
      onSubmit={handleSubmit((values) => {
        const idempotencyKey = keys.keyFor(
          `reset-confirm:${fragment.token}\u0000${values.password}`,
        )
        reset.mutate(
          { token: fragment.token, password: values.password, idempotencyKey },
          {
            onSuccess: () => keys.clear(),
          },
        )
      })}
    >
      {reset.isError ? (
        <Alert variant="destructive">
          <AlertCircle aria-hidden="true" />
          <AlertDescription>
            {reset.error instanceof Error
              ? reset.error.message
              : 'Penyimpanan sandi gagal. Coba lagi.'}
          </AlertDescription>
        </Alert>
      ) : null}

      <div className="space-y-2">
        <Label htmlFor="new-password">Sandi baru</Label>
        <Input
          id="new-password"
          type="password"
          autoComplete="new-password"
          className={authStyles.field}
          aria-invalid={errors.password ? 'true' : 'false'}
          aria-describedby="new-password-help"
          disabled={pending}
          {...register('password')}
        />
        {errors.password ? (
          <p role="alert" className={authStyles.fieldError}>
            {errors.password.message}
          </p>
        ) : null}
        <p id="new-password-help" className={authStyles.helper}>
          Minimal 12 karakter, maksimal 128 karakter.
        </p>
      </div>

      <div className="space-y-2">
        <Label htmlFor="confirm-new-password">Ulangi sandi baru</Label>
        <Input
          id="confirm-new-password"
          type="password"
          autoComplete="new-password"
          className={authStyles.field}
          aria-invalid={errors.confirmPassword ? 'true' : 'false'}
          aria-describedby={errors.confirmPassword ? 'confirm-new-password-error' : undefined}
          disabled={pending}
          {...register('confirmPassword')}
        />
        {errors.confirmPassword ? (
          <p id="confirm-new-password-error" role="alert" className={authStyles.fieldError}>
            {errors.confirmPassword.message}
          </p>
        ) : null}
      </div>

      <Button type="submit" className={authStyles.action} disabled={pending}>
        {pending ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {pending ? 'Menyimpan…' : 'Simpan sandi baru'}
      </Button>

      <p className={authStyles.helper}>
        Token hanya berlaku sekali. Menyimpan sandi baru tidak langsung memasukkan kamu ke
        workspace.
      </p>
    </form>
  )
}
