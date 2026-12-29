import type { Metadata } from 'next'
import Link from 'next/link'

import { Card, CardContent, CardDescription, CardFooter, CardHeader } from '@/components/ui/card'
import { PasswordResetConfirmForm } from '@/features/auth/components/password-reset-confirm-form'
import { authStyles } from '@/features/auth/lib/auth-styles'

export const metadata: Metadata = {
  title: 'Sandi baru',
}

export default function PasswordResetConfirmPage() {
  return (
    <Card className={authStyles.card}>
      <CardHeader>
        <h1 className={authStyles.heading}>Sandi baru</h1>
        <CardDescription className="mt-2">
          Simpan sandi baru untuk akunmu. Tautan ini hanya bisa dipakai sekali.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <PasswordResetConfirmForm />
      </CardContent>
      <CardFooter className="justify-center gap-1.5 text-sm text-muted-foreground">
        Tautan kedaluwarsa?
        <Link href="/authentication/lupa-kata-sandi" className={authStyles.inlineLink}>
          Minta yang baru
        </Link>
      </CardFooter>
    </Card>
  )
}
