import { notFound, redirect } from 'next/navigation'
import { PlansPage } from '@/features/billing/plans-page'
import { loginRedirectPath } from '@/lib/auth/route-guard'
import { getSession } from '@/lib/auth/session'

export const metadata = { title: 'Subscription plans' }

export default async function Page() {
  const session = await getSession()
  if (!session) redirect(loginRedirectPath('/admin/plans'))
  if (session.role !== 'ADMIN') notFound()
  return <PlansPage email={session.email} accountId={session.sub} />
}
