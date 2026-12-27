import type { Metadata } from 'next'
import { redirect } from 'next/navigation'

import { LoginForm } from '@/features/auth/components/login-form'
import { safeNextPath } from '@/lib/auth/route-guard'
import { getSession } from '@/lib/auth/session'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'

export const metadata: Metadata = {
  title: 'Sign in',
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
    <Card className="w-full max-w-sm">
      <CardHeader>
        <CardTitle>Sign in to OXII</CardTitle>
        <CardDescription>Use your demo workspace credentials to continue.</CardDescription>
      </CardHeader>
      <CardContent>
        <LoginForm nextPath={nextPath} />
      </CardContent>
    </Card>
  )
}
