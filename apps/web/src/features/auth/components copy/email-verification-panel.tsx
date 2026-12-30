'use client'

import { AlertCircle, Loader2, MailCheck } from 'lucide-react'
import Link from 'next/link'

import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

import { useRequestEmailVerification } from '../hooks/use-auth'
import { useIdempotencyKeys } from '../hooks/use-idempotency-keys'
import { useTokenFragment } from '../hooks/use-token-fragment'
import { authStyles } from '../lib/auth-styles'
import { TokenUnavailableNotice } from './token-unavailable-notice'

export function EmailVerificationPanel() {
  const fragment = useTokenFragment()
  const verification = useRequestEmailVerification()
  const keys = useIdempotencyKeys()

  if (fragment.kind !== 'token') {
    return (
      <TokenUnavailableNotice
        kind={fragment.kind}
        recoveryHref="/login"
        recoveryLabel="Kembali ke halaman masuk"
      />
    )
  }

  if (verification.isSuccess) {
    return (
      <div className="space-y-5">
        <div className={authStyles.successNotice}>
          <p className="flex items-center gap-2 font-medium text-foreground">
            <MailCheck aria-hidden="true" className="size-4 text-success" />
            Email terverifikasi
          </p>
          <p className="mt-2">
            Akses akun aktif untuk alamat ini. Masuk dengan sandi yang kamu daftarkan untuk
            memastikan sesinya berjalan.
          </p>
        </div>

        <Button asChild className={cn(authStyles.action, 'px-5')}>
          <Link href="/login">Masuk</Link>
        </Button>
      </div>
    )
  }

  const pending = verification.isPending

  return (
    <div className="space-y-5">
      <p className={authStyles.description}>
        Token verifikasi ditemukan di tautan ini. Akun baru diaktifkan setelah kamu menekan tombol
        di bawah.
      </p>

      {verification.isError ? (
        <Alert variant="destructive">
          <AlertCircle aria-hidden="true" />
          <AlertDescription>
            {verification.error instanceof Error
              ? verification.error.message
              : 'Verifikasi gagal. Coba lagi.'}
          </AlertDescription>
        </Alert>
      ) : null}

      <Button
        type="button"
        className={authStyles.action}
        disabled={pending}
        onClick={() => {
          const idempotencyKey = keys.keyFor(`verify:${fragment.token}`)
          verification.mutate(
            { token: fragment.token, idempotencyKey },
            {
              onSuccess: () => keys.clear(),
            },
          )
        }}
      >
        {pending ? <Loader2 className="animate-spin" aria-hidden="true" /> : null}
        {pending ? 'Memverifikasi…' : 'Verifikasi email'}
      </Button>

      <p className={authStyles.helper}>
        Token hanya berlaku sekali. Bila token sudah terpakai atau kedaluwarsa, buka tautan terbaru
        dari email verifikasi; percobaan yang gagal tidak mengubah akun.
      </p>
    </div>
  )
}
