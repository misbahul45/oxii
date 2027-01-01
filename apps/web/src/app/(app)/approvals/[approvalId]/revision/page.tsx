import { redirect } from 'next/navigation'

import { ApprovalRevisionPage } from '@/features/approval/components/approval-revision-page'
import { getSession } from '@/lib/auth/session'

export default async function Page({ params }: { params: Promise<{ approvalId: string }> }) {
  const { approvalId } = await params
  if (!(await getSession())) {
    redirect(`/login?next=${encodeURIComponent(`/approvals/${approvalId}/revision`)}`)
  }
  return <ApprovalRevisionPage approvalId={approvalId} />
}
