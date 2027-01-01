import { redirect } from 'next/navigation'
import { PaymentsPage } from '@/features/billing/payments-page'
import { loginRedirectPath } from '@/lib/auth/route-guard'
import { getSession } from '@/lib/auth/session'

export const metadata = { title: 'Tagihan dan pembayaran' }

export default async function BillingPaymentsRoute() {
  const session = await getSession()
  if (!session) redirect(loginRedirectPath('/billing/payments'))
  return <PaymentsPage />
}
