import type { Metadata } from 'next'
import Link from 'next/link'
import { redirect } from 'next/navigation'

import { AuthPanel } from '@/features/auth/components/auth-panel'
import { RegisterForm } from '@/features/auth/components/register-form'
import { authStyles } from '@/features/auth/lib/auth-styles'
import { safeNextPath } from '@/lib/auth/route-guard'
import { getSession } from '@/lib/auth/session'

export const metadata: Metadata = {
  title: 'Buat akun',
}

export default async function RegisterPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string }>
}) {
  const params = await searchParams
  const nextPath = safeNextPath(params.next)
  const session = await getSession()
  if (session) redirect(nextPath)

  return (
    <AuthPanel
      title="Buat akun"
      accent="OXII"
      description="Daftarkan email dan sandi. Akun langsung aktif setelah pendaftaran."
      footer={
        <>
          Sudah punya akun?
          <Link href="/login" className={authStyles.inlineLink}>
            Masuk
          </Link>
        </>
      }
    >
      <RegisterForm />
    </AuthPanel>
  )
}
