import { redirect } from 'next/navigation'

import { ApprovalRevisionPage } from '@/features/approval/components/approval-revision-page'
import { getSession } from '@/lib/auth/session'

export default async function Page() {
  if (!(await getSession())) {
    redirect('/login?next=%2Fapprovals%2Frevision')
  }
  return <ApprovalRevisionPage />
}
