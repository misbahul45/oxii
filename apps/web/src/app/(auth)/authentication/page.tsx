import type { Metadata } from 'next'
import Link from 'next/link'
import { redirect } from 'next/navigation'

import { Card, CardContent, CardDescription, CardFooter, CardHeader } from '@/components/ui/card'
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
    <Card className={authStyles.card}>
      <CardHeader>
        <h1 className={authStyles.heading}>Buat akun OXII</h1>
        <CardDescription className="mt-2">
          Daftarkan email dan sandi. Akun aktif setelah alamat email terverifikasi.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <RegisterForm />
      </CardContent>
      <CardFooter className="justify-center gap-1.5 text-sm text-muted-foreground">
        Sudah punya akun?
        <Link href="/login" className={authStyles.inlineLink}>
          Masuk
        </Link>
      </CardFooter>
    </Card>
  )
}
