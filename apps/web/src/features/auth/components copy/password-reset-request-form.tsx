'use client'

import { zodResolver } from '@hookform/resolvers/zod'
import { AlertCircle, Loader2, MailCheck } from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'
import { useForm } from 'react-hook-form'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

import { useRequestPasswordReset } from '../hooks/use-auth'
import { useIdempotencyKeys } from '../hooks/use-idempotency-keys'
import { authStyles } from '../lib/auth-styles'
import {
  passwordResetRequestFormSchema,
  type PasswordResetRequestFormValues,
} from '../schemas/auth.schema'

export function PasswordResetRequestForm() {
  const requestReset = useRequestPasswordReset()
  const keys = useIdempotencyKeys()
  const [requestedEmail, setRequestedEmail] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<PasswordResetRequestFormValues>({
    resolver: zodResolver(passwordResetRequestFormSchema),
    defaultValues: { email: '' },
    mode: 'onSubmit',
  })

  const pending = isSubmitting || requestReset.isPending

  if (requestedEmail) {
    return (
      <div className="space-y-4">
        <div className={authStyles.successNotice}>
          <p className="flex items-center gap-2 font-medium text-foreground">
            <MailCheck aria-hidden="true" className="size-4 text-success" />
            Permintaan diterima
          </p>
          <p className="mt-2">
            Bila <span className="font-medium text-foreground">{requestedEmail}</span> terdaftar dan
            sudah terverifikasi, tautan pengaturan sandi sedang dikirim ke alamat itu.
          </p>
        </div>

        <p className={authStyles.helper}>
          Tautan hanya berlaku sekali dan bisa kedaluwarsa. Jawaban ini sama untuk semua alamat,
          jadi tidak ada cara memastikan dari halaman ini apakah alamat itu terdaftar.
        </p>

        <Link href="/login" className={authStyles.inlineLink}>
          Kembali ke halaman masuk
        </Link>
      </div>
    )
  }

  return (
    <form
      noValidate
      aria-label="Minta tautan pengaturan sandi"
      className="space-y-5"
      onSubmit={handleSubmit((values) => {
        const idempotencyKey = keys.keyFor(`reset:${values.email}`)
        requestReset.mutate(
          { email: values.email, idempotencyKey },
          {
            onSuccess: () => {
              keys.clear()
              setRequestedEmail(values.email)
            },
          },
        )
      })}
    >
      {requestReset.isError ? (
        <Alert variant="destructive">
          <AlertCircle aria-hidden="true" />
          <AlertDescription>
            {requestReset.error instanceof Error
              ? requestReset.error.message
              : 'Permintaan gagal. Coba lagi.'}
          </AlertDescription>
        </Alert>
      ) : null}

      <div className="space-y-2">
        <Label htmlFor="reset-email">Email</Label>
        <Input
          id="reset-email"
          type="email"
          autoComplete="email"
          inputMode="email"
          placeholder="nama@perusahaan.id"
          className={authStyles.field}
          aria-invalid={errors.email ? 'true' : 'false'}
          aria-describedby={errors.email ? 'reset-email-error' : undefined}
          disabled={pending}
          {...register('email')}
        />
        {errors.email ? (
          <p id="reset-email-error" role="alert" className={authStyles.fieldError}>
            {errors.email.message}
          </p>
        ) : null}
      </div>

      <Button type="submit" className={authStyles.action} disabled={pending}>
        {pending ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {pending ? 'Mengirim…' : 'Kirim tautan'}
      </Button>

      <p className={authStyles.helper}>
        Tautan berlaku sekali dan hanya dikirim ke alamat yang sudah terverifikasi.
      </p>
    </form>
  )
}
