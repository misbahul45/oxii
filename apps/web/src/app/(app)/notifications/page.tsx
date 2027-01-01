'use client'
import { Inbox } from '@/features/notifications/inbox'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'
import { Button } from '@/components/ui/button'
export default function NotificationsPage() {
  const workspace = useCurrentWorkspace()
  const slug = workspace.data?.workspace_slug
  if (!slug)
    return (
      <main className="p-8">
        {workspace.isLoading ? (
          'Memuat usaha…'
        ) : (
          <Button onClick={() => workspace.refetch()}>Muat ulang usaha</Button>
        )}
      </main>
    )
  return <Inbox key={slug} slug={slug} />
}
