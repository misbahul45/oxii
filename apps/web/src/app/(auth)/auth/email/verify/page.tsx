import type { Metadata } from 'next'
import Link from 'next/link'

import { Card, CardContent, CardDescription, CardFooter, CardHeader } from '@/components/ui/card'
import { EmailVerificationPanel } from '@/features/auth/components/email-verification-panel'
import { authStyles } from '@/features/auth/lib/auth-styles'

export const metadata: Metadata = {
  title: 'Verifikasi email',
  referrer: 'no-referrer',
}

export default function EmailVerifyPage() {
  return (
    <Card className={authStyles.card}>
      <CardHeader>
        <h1 className={authStyles.heading}>Verifikasi email</h1>
        <CardDescription className="mt-2">
          Aktifkan akun dengan token dari email verifikasi.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <EmailVerificationPanel />
      </CardContent>
      <CardFooter className="justify-center gap-1.5 text-sm text-muted-foreground">
        Sudah terverifikasi?
        <Link href="/login" className={authStyles.inlineLink}>
          Masuk
        </Link>
      </CardFooter>
    </Card>
  )
}
