import { redirect } from 'next/navigation'

import { PolicyActivatePage } from '@/features/automation-policy/components/policy-activate-page'
import { getSession } from '@/lib/auth/session'

export default async function Page({ params }: { params: Promise<{ policyId: string }> }) {
  const { policyId } = await params
  if (!(await getSession())) {
    redirect(`/login?next=${encodeURIComponent(`/automation/policies/${policyId}/activate`)}`)
  }
  return <PolicyActivatePage policyId={policyId} />
}
