import type { Metadata } from 'next'
import Link from 'next/link'
import { redirect } from 'next/navigation'

import { Card, CardContent, CardDescription, CardFooter, CardHeader } from '@/components/ui/card'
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
    <Card className={authStyles.card}>
      <CardHeader>
        <h1 className={authStyles.heading}>Masuk ke OXII</h1>
        <CardDescription className="mt-2">
          Lanjutkan pekerjaan yang sedang berjalan di workspace-mu.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <LoginForm nextPath={nextPath} />
      </CardContent>
      <CardFooter className="justify-center gap-1.5 text-sm text-muted-foreground">
        Belum punya akun?
        <Link href="/authentication" className={authStyles.inlineLink}>
          Buat akun
        </Link>
      </CardFooter>
    </Card>
  )
}
