import type { WorkspaceDetail } from '@/features/workspace/schemas/workspace.schema'

export function canAccessKnowledge(workspace: WorkspaceDetail | undefined): boolean {
  return (
    workspace?.membership_status === 'active' &&
    (workspace.membership_role === 'owner' || workspace.membership_role === 'editor')
  )
}
