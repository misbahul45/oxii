import type { Metadata } from 'next'
import Link from 'next/link'

import { AuthPanel } from '@/features/auth/components/auth-panel'
import { EmailVerificationPanel } from '@/features/auth/components/email-verification-panel'
import { authStyles } from '@/features/auth/lib/auth-styles'

export const metadata: Metadata = {
  title: 'Verifikasi email',
  referrer: 'no-referrer',
}

export default function EmailVerifyPage() {
  return (
    <AuthPanel
      title="Verifikasi"
      accent="email"
      description="Aktifkan akun dengan token dari email verifikasi."
      footer={
        <>
          Sudah terverifikasi?
          <Link href="/login" className={authStyles.inlineLink}>
            Masuk
          </Link>
        </>
      }
    >
      <EmailVerificationPanel />
    </AuthPanel>
  )
}
