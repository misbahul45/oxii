import { redirect } from 'next/navigation'

import { PolicyActivatePage } from '@/features/automation-policy/components/policy-activate-page'
import { getSession } from '@/lib/auth/session'

export default async function Page() {
  if (!(await getSession())) {
    redirect('/login?next=%2Fautomation%2Fpolicies%2Factivate')
  }
  return <PolicyActivatePage />
}
