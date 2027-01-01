import { redirect } from 'next/navigation'

import { ApprovalPage } from '@/features/approval/components/approval-page'
import { getSession } from '@/lib/auth/session'

export default async function Page() {
  if (!(await getSession())) {
    redirect('/login?next=%2Fapproval')
  }
  return <ApprovalPage />
}
