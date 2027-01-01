import { redirect } from 'next/navigation'

import { AutomationPolicyPage } from '@/features/automation-policy/components/automation-policy-page'
import { getSession } from '@/lib/auth/session'

export default async function Page() {
  if (!(await getSession())) {
    redirect('/login?next=%2Fautomation-policy')
  }
  return <AutomationPolicyPage />
}
