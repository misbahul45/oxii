import type { Metadata } from 'next'
import Link from 'next/link'
import { redirect } from 'next/navigation'

import { Card, CardContent, CardDescription, CardFooter, CardHeader } from '@/components/ui/card'
import { PasswordResetRequestForm } from '@/features/auth/components/password-reset-request-form'
import { authStyles } from '@/features/auth/lib/auth-styles'
import { getSession } from '@/lib/auth/session'

export const metadata: Metadata = {
  title: 'Atur ulang sandi',
}

export default async function PasswordResetRequestPage() {
  const session = await getSession()
  if (session) redirect('/dashboard')

  return (
    <Card className={authStyles.card}>
      <CardHeader>
        <h1 className={authStyles.heading}>Atur ulang sandi</h1>
        <CardDescription className="mt-2">
          Masukkan email akunmu. Tautan pengaturan sandi hanya dikirim bila alamat itu terdaftar.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <PasswordResetRequestForm />
      </CardContent>
      <CardFooter className="justify-center gap-1.5 text-sm text-muted-foreground">
        Ingat sandinya?
        <Link href="/login" className={authStyles.inlineLink}>
          Masuk
        </Link>
      </CardFooter>
    </Card>
  )
}
