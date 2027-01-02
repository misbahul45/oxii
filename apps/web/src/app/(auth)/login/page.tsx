import type { Metadata } from 'next'
import Link from 'next/link'
import { redirect } from 'next/navigation'

import { AuthPanel } from '@/features/auth/components/auth-panel'
import { LoginForm } from '@/features/auth/components/login-form'
import { authStyles } from '@/features/auth/lib/auth-styles'
import { safeNextPath } from '@/lib/auth/route-guard'
import { getSession } from '@/lib/auth/session'

export const metadata: Metadata = {
  title: 'Masuk',
}

export default async function LoginPage({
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
      title="Masuk ke"
      accent="OXII"
      description="Lanjutkan pekerjaan yang sedang berjalan di workspace-mu."
      footer={
        <>
          Belum punya akun?
          <Link href="/authentication" className={authStyles.inlineLink}>
            Buat akun
          </Link>
        </>
      }
    >
      <LoginForm nextPath={nextPath} />
    </AuthPanel>
  )
}
